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
  what is on screen. `lessonOpen` (`lessonEntry !== null` in `App.tsx`) now reaches `TodayScreen` →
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
- **A reworded banner can go stale on a re-read.** When the serve reworded the Check once banner and a later re-read
  says false (the learner has since had the lesson on screen), the banner keeps "a new lesson reply covers this": the
  re-read returns only the flag, and the client cannot restore the server's original sentence. The consequence it
  states (practice, your check comes back later) stays true; only "new" goes stale, until the next serve. Fixing it
  needs the re-read to return the banner (a backend change).
- A desk lesson window closing does not flip `lessonOpen`; Today and practice are not on screen with the desks, and the
  window's return still reads.

## Found in Stage 1 or the design

- **Stage 1 defect (not fixed here: backend behaviour).** On the desktop a diagnostic short check is served through
  `get_practice_item` with a session (and `get_probe_contract` beside it), not by another door. `_say_lesson_reply`
  never looks at the probe contract, so such a serve can carry `lessonReplyLine: true` (and reword its Check once
  banner, though the screen shows the probe's own view instead). Stage 1's record says "Diagnostic short checks and a
  lesson's quick questions are served by other doors, which carry no line"; for the desktop's short checks that is not
  so. The desktop hides the line itself until the probe contract has loaded and when it is active; the re-read RPC has
  the same gap; the phone (Stage 3) should guard the same way or the server should exclude an active probe
  presentation.
- §3.6's "through the desktop's query cache" is not how either Today surface reads lessons; replaced as above.
- §9 names only `ContinueLessonCard`; the simple shell's Today (`TodayPlace`'s `OpenLessons`) lists open lessons too and
  got the same row.
- §5.2's "where today's server sentence says you've seen this answer… otherwise a quiet line" leaves the client to tell
  which; the rule used here is above (a shown intent banner with the flag true is the reworded one), and it depends on
  the server never pairing `lessonReplyLine: true` with a non-reworded banner, true at this tip.
