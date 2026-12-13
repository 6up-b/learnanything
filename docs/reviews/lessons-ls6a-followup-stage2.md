# LS6a follow-up, Stage 2: the desktop (record)

Branch `lessons/ls6a-followup-stage2`, stacked on Stage 1's tip `01cd3ec432`. Design:
[lessons-ls6a-followup-design.md](lessons-ls6a-followup-design.md) (§5, §9 "Stage 2", §10, §13); Stage 1's record:
[lessons-ls6a-followup-stage1.md](lessons-ls6a-followup-stage1.md). Desktop only: no Python, phone or migration change.

Owner decisions applied: Today's row is *Your lesson on X has a new reply* with **Read it**, which behaves exactly as
Continue, shown whenever the server says a reply is unopened; the practice line names no lesson and offers no
navigation or button; feedback says *A new lesson reply covered this answer, so it counts as practice.*; nothing for a
held lesson. All client copy is in `apps/learnloop-tauri/src/copy/lessonReplies.ts`.

## Built, against §9 Stage 2

- **`copy/lessonReplies.ts`** (new): `NEW_REPLY_LEAD` / `NEW_REPLY_TAIL` / `lessonNewReplyLine(title)`, `READ_IT`,
  `LESSON_REPLY_PRACTICE_LINE`, `LESSON_REPLY_FEEDBACK_LINE`, and `LESSON_REPLY_SENTENCES` for the plain-words checks. A
  pure module the phone can read through `@desktop`. `app/helpReveals.ts` imports and re-exports the feedback line, so
  it sits beside the lines it replaces (§5.7) while its words live with the rest.
- **Today's row.** Two desktop Today surfaces list open lessons, and both got the row: `screens/today/ContinueLessonCard.tsx`
  (the classic Today, the one §9 names) and `OpenLessons` in `screens/today/TodayPlace.tsx` (the simple shell's Today,
  which the design does not mention). `saysNewReply(lesson)` is `newReply === true && !held`: the server already forces
  false for a held lesson, and the row never trusts a stray true beside `held`; `null` (a lesson whose screen records no
  intervals) keeps Continue. **Read it** calls the same `onStartLesson({ kind: "resume", lessonId })` as Continue; only
  the label and the sentence change. Close it stays.
- **The re-read** (`app/useReadAgainOnReturn.ts`, new): Today reads `lesson.open_lessons` on mount, again when the
  lesson over it closes, and again when the window comes back to the foreground (`focus`, or `visibilitychange` to
  visible); nothing is read while a lesson is open over the screen; only the latest read is applied; a failed read keeps
  what is on screen (the review round changed this: claims are held back until a read succeeds, see its section). `lessonOpen` (`lessonEntry !== null` in `App.tsx`) now reaches `TodayScreen` →
  `ContinueLessonCard` and `PracticeScreen`; `TodayPlace` already had it.
- **Waiting for the last intervals (§3.6), and how.** The overlay's close unmounts `LessonScreen`; `LessonView`'s
  activity effect cleanup calls `tracker.stop()`, which issues the screen's last intervals synchronously, or, when a
  send is already pending, queues them for the same round, which sends them when that send completes (Stage 0's drain).
  `stop()` returned nothing, so nothing could wait on it. `screens/lessonActivity.ts` now records, at `stop()`, the
  round then on its way in a module-level set of closing rounds, and exports `lessonActivityInFlight()`: null when no
  closed screen's last intervals are on their way, else a promise that settles when they are delivered or have failed
  (a failed round ends; its intervals are held for a later screen as before). Only closed screens' rounds count, so a
  still-open screen's pending send never holds up the read. The hook, on the `lessonOpen` true→false render, looks one
  microtask later (so the tracker's cleanup has run whatever order React runs the commit's cleanups in), then reads at
  once if nothing is on its way, or after the wait. The test *closing the lesson overlay reads the lessons again and the
  label goes* holds a pending send, closes, and asserts no read until both the earlier send and the queued last batch
  complete; it fails with the wait removed (checked).
  Not the design's mechanism: §3.6 said "through the desktop's query cache: a lessons tag invalidated by the overlay's
  close". Neither surface reads lessons through the query cache today, and `TodayPlace` already re-read on the
  `lessonOpen` flip; a cache tag would not have waited for the intervals either. So the flip plus the wait, shared by
  both Today surfaces and the practice screen.
- **The practice line** (`screens/PracticeScreen.tsx`): one quiet line (`data-testid="lesson-reply-line"`) above the
  question, below the banner, with no button and no lesson named. Shown when the latest answer (the serve's
  `lessonReplyLine`, or a later re-read) is true and the screen is one it belongs on: the probe contract has loaded and
  this is not a short check (`probeActive`), no assessment hold (exam or later check), not teach-back, not a check on
  your own (`activeFollowupKind` cold, or a cold intent view), and not an answer the learner opened primed (§5.6, "chosen
  help"). The server excludes most of these itself; the client checks them anyway (see the probe defect below).
  **Where a reworded server sentence is on screen, no line**: the desktop shows `intentCheck.banner` and never the
  eligibility message. With `lessonReplyLine` true, a banner on screen can only be the reworded Check once banner (the
  server excludes the cold banners, and the "being answered in the Reader" banner only appears while an inline check is
  open, when the line is false), so the rule is "no line when an intent banner is shown"; the withdrawn cold
  follow-up's reworded message is not shown on the desktop, so the quiet line is. While an inline check is open the
  server says false on both the serve and the re-read, so no line appears (Stage 1).
  The re-read is `practice.lesson_reply_line` (`api.practiceLessonReplyLine({ practiceItemId, sessionId })`, new Tauri
  passthrough `practice_lesson_reply_line` in `commands.rs`/`main.rs`), on the lesson-overlay close (after the wait) and
  on the window's return, never by calling `get_practice_item` again; it is not asked on screens the line cannot be on.
  A new serve's answer replaces an earlier re-read.
- **Feedback**: `helpCountLines` puts `LESSON_REPLY_FEEDBACK_LINE` in place of the tutor line and of *◌ Practice with
  help.* whenever `lessonReplyPrimed` is true, whether or not `autoPrimed` is (the delayed-only priming); the "found
  after you submitted" line still follows when it applies. In `screens/FeedbackScreen.tsx`, `AutoPrimedNote` (with its
  "% already shown" and its promise of a later check) is replaced whole by `LessonReplyNote` under the same flag, in
  both places it renders. `withoutHelp` is unchanged: the lesson line names no reply and quotes nothing, like the tutor
  line it replaces, which stays while a follow-up holds the feedback.
- **DTO fields** (`api/dto.ts`, hand-written; no generated types or contract test cover these interfaces):
  `OpenLessonDto.newReply?: boolean | null`, `PracticeItemDetail.lessonReplyLine?: boolean`,
  `FeedbackBundle.lessonReplyPrimed?: boolean`. `PhoneOpenLessonDto` and every phone contract file are untouched
  (Stage 3). The bridge contract (`tests/test_desktop_rpc_contract.py`, which checks client.ts, main.rs, commands.rs and
  the sidecar decorators together) passes: 5 passed.
- **Deny-list renders**: each new state is rendered and checked with `findJargon` in its own test (the Today row, held
  and not; the practice line; the feedback surface and details); `copy/denyList.test.tsx` checks every sentence in
  `LESSON_REPLY_SENTENCES`; the TodayPlace row is checked in `TodayPlace.test.tsx`.

## Tests

`npx vitest run <paths> --maxWorkers=4`, explicit paths only.

| §9 test | file | |
|---|---|---|
| *a new reply turns Continue into Read it* | `screens/today/ContinueLessonCard.newReply.test.tsx` | pass |
| *a held lesson keeps Continue and says nothing new* | same | pass |
| *closing the lesson overlay reads the lessons again and the label goes* | same | pass (fails with the wait removed) |
| *returning to the window reads them again* | same | pass |
| *the line shows without any button when the serve says so* (simple and classic) | `screens/PracticeScreen.lessonReply.test.tsx` | pass |
| *it is read again on returning from the lesson and goes* | same | pass |
| *no line in an exam sitting or a short check* | same | pass (fails with the short-check guard removed) |
| *the lesson line replaces the tutor line and the help line, also when autoPrimed is false* | `app/helpReveals.lessonReply.test.ts` | pass |
| *other answers keep today's constants* | same | pass |
| Deny-list renders of each new state | the three files above, `copy/denyList.test.tsx`, `screens/today/TodayPlace.test.tsx` | pass |

Added beside them: Read it and Continue open lessons the same way; an unknown (`null`) flag keeps Continue; a close
with nothing on its way reads at once; a window's return while a lesson is open reads nothing; only the latest read is
shown (`ContinueLessonCard.newReply.test.tsx`); no line when the serve says no; the window's return makes the line
appear; no line on a check on your own or a primed answer; no second line under the reworded banner
(`PracticeScreen.lessonReply.test.tsx`); the AutoPrimedNote replaced whole, with and without `autoPrimed`
(`FeedbackScreen.helpReveals.test.tsx`); the TodayPlace row, held and not, with its focus re-read
(`TodayPlace.test.tsx`); the tracker tells a reader when a closed screen's last intervals are delivered, and when its
last send fails (`screens/lessonActivity.test.ts`).

Runs: the 79 related files (every `App*`, `TodayScreen*`, `today/*`, `PracticeScreen*`, `FeedbackScreen*`,
`feedback/*`, `LessonScreen*`, `LessonView*`, `copy/*`, `helpReveals*` and `lessonActivity` test): 1,384 passed; then,
after the tracker change to closing rounds only, `lessonActivity`, `ContinueLessonCard.newReply`, `TodayPlace` and
`denyList`: 615 passed. `npm run typecheck` clean. `tests/test_desktop_rpc_contract.py` 5 passed. No snapshot, golden
or pin was written.

## Not done, not verified

- `cargo check` was not run (a fresh worktree would build Tauri from scratch); the Rust change is one
  `sidecar_passthrough!` line and one handler-list entry, both checked by the bridge contract test.
- Not run in the real app: no sidecar, no Tauri window. The wait is verified against the tracker in jsdom, not against
  React's ordering in the built app (the one-microtask look covers either cleanup order).
- The phone (Stage 3), the counters (Stage 4). Through the shared `helpCountLines`, the phone's feedback will say the
  lesson line as soon as its bundle carries `lessonReplyPrimed` (§5.5 wants that); its own `AutoPrimedNote`-like
  surfaces were not looked at.
- ~~A reworded banner can go stale on a re-read.~~ Fixed in the review round: the re-read now returns the banner
  worded for its answer (below).
- A desk lesson window closing does not flip `lessonOpen`; Today and practice are not on screen with the desks, and the
  window's return still reads.

## Found in Stage 1 or the design

- **Stage 1's "other doors" sentence was wrong, but the consequence I reported was overstated.** On the desktop a
  diagnostic short check is served through `get_practice_item` with a session (beside `get_probe_contract`), not by
  another door, and neither line path looked at it. But every probe commit and serve passes the one eligibility
  decision for a probe, which refuses an item whose answer a submit would count as shown, and a lesson reply that alone
  makes the answer practice is such a reveal: the probe contract then ends the presentation unshown
  (`probe_item_answer_shown`) and the item is ordinary practice. So no short check was ever actually served with a true
  line (checked on a real combined serve in the review round). The exclusion was added anyway, read only, as a guard
  (below), and Stage 1's record is corrected.
- §3.6's "through the desktop's query cache" is not how either Today surface reads lessons; replaced as above.
- §9 names only `ContinueLessonCard`; the simple shell's Today (`TodayPlace`'s `OpenLessons`) lists open lessons too and
  got the same row.
- §5.2's "where today's server sentence says you've seen this answer… otherwise a quiet line" leaves the client to tell
  which; the rule used here is above (a shown intent banner with the flag true is the reworded one), and it depends on
  the server never pairing `lessonReplyLine: true` with a non-reworded banner, true at this tip.

## What the adversarial review changed (one fix round)

The review of `01cd3ec432..47a09dd61c` ("land after fixes") gave six findings. Each was checked in the code first;
all were right, with one correction to finding 4's consequence (above and in 4 below). Backend changes were allowed
for findings 1 and 4 only.

1. **The re-read refreshes the banner with the flag.** `practice.lesson_reply_line` now returns
   `{lessonReplyLine, practiceBanner, withdrawnMessage, readFailed}`. `practiceBanner` is the Check once made practice
   banner worded for the answer now (null when the item is not one now); `withdrawnMessage` is what a cold follow-up
   withdrawn because its answer was shown says now (the client uses it only where its serve said so; the desktop never
   shows that message, so it is carried for the phone). Both come from one wording function shared with the serve's
   shell, `lesson_reply_line.worded`, which goes both ways (the original withdrawal sentence is now the named constant
   `serve_eligibility.COLD_CHECK_ANSWER_SHOWN_MESSAGE`, bytes unchanged). The screen
   (`app/lessonReplyView.ts`, pure) changes banner and line together: a reply no longer new takes the cause back to
   "you've seen this answer", a reply that became new rewords it, and a reworded banner whose item is no longer a Check
   once loses its cause. The consequence text is kept throughout; while unknown, a banner that names the reply shows
   only its consequence (`PRACTICE_CONSEQUENCE_ONLY`, client copy). Not on the phone allowlist.
2. **Unknown state.** `useReadAgainOnReturn` returns `unknown`: true from a return (or a lesson opening) until a read
   succeeds, and after a failed read (a transport failure, or `readFailed` from the server). Meanwhile Today says only
   Continue (rows, titles and Close it stay) and the practice screen shows no quiet line and no reworded cause. The
   comments that described only a first failure are fixed. Residual: the server's own inner reads
   (`covered_by_new_replies`, `sufficient_alone`) still swallow their failures into "no line" (Stage 1's fail-closed
   choice); only failures in the re-read handler's own reads are reported as `readFailed`.
3. **Results are scoped.** An outstanding read's answer is dropped when a newer serve arrives (`generation`, the
   practice screen's item), a lesson opens, the read stops applying, or the screen unmounts. StrictMode's double mount is
   safe (the first read is dropped, the second applies).
4. **Diagnostic exclusion, read only.** `lesson_reply_line.diagnostic_presentation` (used by the serve's enrichment and
   the re-read through `excluded(..., diagnostic=...)`) follows the probe contract's first steps without its effects: a
   diagnosis in progress that placement does not ignore; a committed presentation for this open decides (this item's:
   a short check; another item's or session's: ordinary); with none, a router-owned episode serves only its pin,
   otherwise the legacy commit-on-open route may commit one; and last, the probe eligibility decision must admit a probe.
   The re-read never calls `get_probe_contract`. Because that eligibility decision refuses a probe on an item a lesson
   reply alone makes practice, this never removes a true line today; it guards against a future route. A first,
   conservative version without the eligibility step wrongly hid a true line on an ordinary item whose topic had a
   diagnosis in progress (found by the new test). The source-string test is replaced by
   `test_a_short_check_served_through_the_desktops_item_serve_gets_no_line_and_no_reworded_banner` (a real serve +
   probe contract + re-read, both before and after a commit, counting probe-contract calls from the re-read).
5. **One coalesced refresh.** Every return (close, focus, visibility) goes through one refresh: it waits for closed
   screens' last intervals, then reads; returns during the wait are covered by that read (focus + visibility = one
   read; a focus during the wait does not read early); a return while the read is on its way gets one more read after it.
   The wait now also ends when another vault is loaded (`onVaultActive`); otherwise its only bound is the desktop's
   request timeout (`LEARNLOOP_SIDECAR_TIMEOUT_SECS`, default 960 s), during which the label is simply held back. No
   hand-set constant was added.
6. **Tests.** New `app/useReadAgainOnReturn.test.tsx`: the close wait through a real React unmount (a stand-in that
   stops its tracker in its effect cleanup, as `LessonView` does; fails with the wait removed), one read for focus +
   visibility, a focus during the wait, a trailing read, unknown through a failed latest read, and stale answers
   dropped on a newer serve, a lesson opening, the read no longer applying and unmount. `ContinueLessonCard.newReply`:
   the close test now unmounts a stand-in lesson screen in the same tree; held-back claims during and after a failed
   refresh; the trailing read. `PracticeScreen.lessonReply`: banner refresh both ways, a reworded banner losing its
   cause, the consequence-only banner while a read is on its way, held-back line through failures and `readFailed`, and
   a newer serve (an in-place re-serve after a card change) dropping an outstanding re-read (fails without the
   generation). `FeedbackScreen.helpReveals`: the classic screen's replacement. Phone
   `Feedback.helpReveals`: the lesson line rendered on the phone through the shared module (phone deps installed with
   `npm ci` in the worktree). `lessonActivity`: the wait ends on another vault's load. Backend: the combined serve test
   above, the re-read banner both ways (writes nothing apart from the test's own interval), the shared wording both
   ways. The `api/client.ts` doc comment that had slid onto the new method is back on `practiceAsPrinted`.

Runs after the round: desktop vitest, the same 80 related files plus the new hook test: 1,404 passed; phone
`src/practice/*.test.tsx`: 162 passed; `npm run typecheck` clean on both apps. Backend: `test_lesson_reply_priming.py`,
`test_lesson_replies.py`, both lesson-step censuses, the check-door censuses and `test_desktop_rpc_contract.py`: 96
passed; `test_architecture.py`, `test_serve_eligibility.py`, `test_serve_eligibility_review.py`,
`test_intent_fix_round4.py`, `test_mobile_phone_contract.py`: 535 passed; `ruff` clean; `lint-imports` 56 kept. No
snapshot, golden or pin was written.

### The structure ratchet (added to the same round)

The landing gate on Stage 1 failed `test_no_structure_number_rose_above_the_golden`. Run before this item, it showed
three rises: `first_level_root_modules` (and its `_not_upgrade` twin) 37 → 38 from Stage 1's root
`learnloop/lesson_replies.py`; `modules_in_an_import_cycle` 221 → 222, which was this round's own doing
(`lesson_reply_line` imported `handlers.practice` for the committed-presentation read and `handlers.queue` for the
withdrawn message, both of which reach back to it); and `src/learnloop/attempts/attempts.py` 5985 → 6025 lines (+40),
from Stage 1's recording in `attempts.py` itself (the draft's fields, the replay carry, `_delayed_priming`, the refusal
words), not from `lesson_priming.py` or `lesson_reply_line.py`. The golden was not written.

- `learnloop/lesson_replies.py` moved to `learnloop/db/lesson_replies.py`. Of the existing first-level packages that
  never reach `attempts` or `teacher` (so `attempts`, `teacher` and the sidecar can all import it with no new
  cross-package cycle), `db` is the lowest whose content fits: it already holds the database's derived reads
  (`attempt_availability`, `evidence_order`, `mastery_seed_inputs`, ...), and the module imports only the lesson store
  and the clock, which the "persistence stays below domain policy" contract allows. Its two entries in the
  "stays outside production" contracts' lists went (they list first-level names; `learnloop.db` is there).
- The cycle: the committed-presentation read moved from `handlers/practice.py` (private) to
  `diagnosis/probe_presentations.committed_presentation_for_open` with its `OTHER_SESSION` sentinel (a pure move; the
  probe contract imports it from there), and `LESSON_REPLY_WITHDRAWN_MESSAGE` moved from `handlers/queue.py` to
  `lesson_reply_line.py` beside `worded`, its only user. `lesson_reply_line` no longer imports any handler.
- After: root modules 37 and cycle modules 221 (back at the golden).
- `attempts.py` (+40, Stage 1's): the orchestrator chose to move the recording out rather than raise the golden. It is
  now 5985, at the golden, by moving logic, not by joining lines or dropping comments that explain why:
  - the five draft fields became one, `lesson_reply_record: lesson_priming.LessonReplyRecord | None`, built by
    `lesson_priming.door_record` (the "recorded now: the rows and openings move on" reason moved into its docstring)
    and `lesson_priming.with_delayed`;
  - the delayed route's record (`_delayed_priming` and the block in `_apply_attempt_in_transaction`) became
    `delayed_check_exposure.primed_and_recorded`, beside `primed_if_exposed`. Not in `lesson_priming` as asked:
    `delayed_check_exposure` already imports `lesson_priming` (function-local), so `lesson_priming` importing it back
    would put both in an import cycle and raise that ratchet;
  - the refusal's lesson-reply words are chosen inside `cold_outcomes.decide` (`lesson_reply_words`), which already
    returns the refusal's words when they differ from the decision's own; same condition, same door-only stage;
  - the payload and replay keys ride with the reveal facts (`reveal_decisions.payload_reveal_facts` /
    `replayed_reveal_facts` call `lesson_priming`), in the same position in the payload, so key order is unchanged;
  - `lesson_priming` joined the file's existing `from learnloop.attempts import ...` line.
  Two structure censuses were updated for the moved site: `test_lesson_steps_ls6b_census.py` classifies
  `delayed_check_exposure:primed_and_recorded`; `test_lesson_steps_ls6a_census.py`'s order check now finds the wrapper
  in `_apply_attempt_in_transaction` and checks the wrapper itself reads `primed_if_exposed`. `lesson_priming.py` is 300
  lines; no file-size or cycle ratchet moved. After: `test_structure_ratchets.py` 3 passed; `test_architecture.py`
  alone 18; `lint-imports` 56 kept; ruff clean; `test_identity_pins.py` alone 376; the grade-application and
  diagnosis-journey goldens, rebuild-equivalence, replay, shadow-rebuild, reveal-verdict and both lesson-reply files
  182 passed; the LS6a and LS6b suites, both lesson-step censuses and the causal cold outcomes 212 passed with one failure, the
  LS6a order census, which was then updated as above (the two censuses: 25 passed; one xfail as before). No golden, pin or snapshot was written.
