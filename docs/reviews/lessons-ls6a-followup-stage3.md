# LS6a follow-up, Stage 3: the phone (record)

Branch `lessons/ls6a-followup-stage3`, stacked on Stage 2's tip `a09170eda7`. Design:
[lessons-ls6a-followup-design.md](lessons-ls6a-followup-design.md) (§5.5, §9 "Stage 3", §10, §13); earlier records:
[stage 1](lessons-ls6a-followup-stage1.md), [stage 2](lessons-ls6a-followup-stage2.md). No change to any decision,
admission, serving or Python handler: the phone's allowlist gains one read-only method, and the rest is the phone app,
the shared copy module and tests.

Owner decisions applied: on the phone a new reply is a quiet line with no lesson button, ending *· read it on your
desktop* (the phone cannot open a lesson as read: phone activity does not count as having it on screen); the question
screen's quiet line names no lesson and has no button; held lessons say nothing.

## Built, against §9 Stage 3

- **The phone contract.** `practice.lesson_reply_line` joins the allowlist's lessons group (`_LF` in
  `src/learnloop_mobile/allowlist.py`): `short`, `retry_safe=True`, no constraint. It serves, claims and writes nothing
  (Stage 1's `test_the_line_read_serves_nothing`; through the host below), so the client may retry it on its own, like
  `lesson.open_lessons` beside it. It is not behind `phone_plan`, `phone_probes` or `phone_reader` (it belongs to none of
  them); the path-parameter rule applies as to every method. `tests/mobile_allowlist_helpers.py`'s `LF_ALLOWED` names
  it. The phone's wrapper is `phone.lessonReplyLine(practiceItemId, sessionId)`.
  - **Regenerated, not hand-edited**, with exactly these commands (from the worktree root, then `apps/learnloop-mobile`):
    1. `LEARNLOOP_UPDATE_PHONE_CONTRACT=1 uv run --no-sync pytest -q -p no:randomly "tests/test_mobile_phone_contract.py::test_the_generated_client_files_are_the_allowlists"`
       (inside the memory-capped scope): `phoneMethods.ts` gains the name in `PHONE_METHODS` and a new
       `ALLOWLIST_DIGEST`; `retryPolicy.json` gains the name in `retrySafe`. Nothing else changed.
    2. `LEARNLOOP_UPDATE_PHONE_CONTRACT=1 npx vitest run src/api/contract.test.ts --maxWorkers=4`, after adding the
       wrapper's example and its `reads` (`lessonReplyLine`, `practiceBanner`, `withdrawnMessage`, `readFailed`) to
       `contract.test.ts`: one new file, `contract/practice.lesson_reply_line.json`; no other contract file changed.
  - The host's contract journey (`tests/test_mobile_phone_contract.py::test_every_reply_carries_what_the_phone_reads`)
    now calls the method and checks the four fields on a real reply.
  - **One identity pin moved, on purpose: `B10.digest`** (`tests/goldens/identities.toml`), the hash of the phone
    allowlist's digest, which hashes every method's name, kind and retry policy, so it must move with any allowlist
    addition (as it did for `lesson.open_lessons`, `123300f7a7`). The orchestrator approved the bump. Written with
    `python tests/test_identity_pins.py --write` under `env -i` (PATH, an empty HOME and an empty
    `LEARNLOOP_CONFIG_DIR`), in its own commit right after the allowlist's; `git diff` of `identities.toml` was the
    `B10.digest` line alone, and `identity_shapes.toml` did not change. No other pin, golden or snapshot moved.
- **The phone's protection layers on the result.** The host dispatches into the sidecar's own handler under a phone
  `RequestOrigin`, so the handler's layers hold: no line while an inline check is open (the goal lens may hold the
  reply's lesson), the day's randomized check read under the phone's origin (`_randomized_check` returns false for a
  desktop call), an assessment hold, a cold follow-up or Check once, teach-back and a short check excluded, and a read
  that fails says `readFailed`. The answer names no lesson, so the reserved-material layer has nothing to filter. The
  check door lists the method as open (Stage 1). Tested through the real host (below).
- **`OpenLessons.tsx`** (the phone's Today): a lesson with `newReply === true`, not held and with a title, reads
  *Your lesson on **X** has a new reply · read it on your desktop.* (`data-new-reply`), with no button or link. Without
  the flag (false, or absent from an older host) it stays *… is open · continue it on your desktop.* Held, or being read
  again: the neutral line, as before; the row never trusts a stray `newReply` beside `held`. A read that fails shows no
  line at all (as before), so nothing affirmative. New: Today shown again over an answer cached earlier (another tab and
  back) marks that answer stale before the read starts, so it reads once and is neutral until the read lands; before,
  the cached answer was shown while it revalidated, which for this claim could announce a reply the learner had since
  read on the desktop. This also applies to the title (the same rule the file already stated for invalidations). The
  foreground and queue-invalidation re-reads are unchanged, and the query cache already coalesces them: a return while
  a read is on its way makes the cache read once more after it, and the earlier answer lands still "being read again".
- **`QuestionScreen.tsx`** (the phone's question): one quiet line (`data-testid="lesson-reply-line"`,
  `LESSON_REPLY_PRACTICE_LINE`), below the banner and the eligibility message, above the question, naming no lesson and
  with no button.
  - Where it may show (`lessonReplyMayShow`): the item and its probe contract loaded (they load together), not a short
    check (`probeActive`, answered here or waiting for the desktop), no assessment hold, not teach-back, no active
    follow-up, no cold Check once, and not the day's randomized check (`noHelp` on the target or the serve). The server
    says the same; the screen checks anyway.
  - **Only where no reworded server sentence is on screen.** The phone shows both server sentences: the intent banner
    and, unlike the desktop, the eligibility message. With the line true, the banner is the reworded Check once banner
    and a message whose reason is `cold_check_answer_shown` is the reworded withdrawal; under either there is no quiet
    line. Another eligibility message is left as served, and the quiet line shows beside it.
  - **The re-read**: `practice.lesson_reply_line` on every return to the foreground (`focus`, or `visibilitychange` to
    not hidden), never `get_practice_item` again. Its answer refreshes the banner (`practiceBanner`), the withdrawal
    message (`withdrawnMessage`, used only where the serve's eligibility had that reason) and the line together: a reply
    no longer new takes each cause back to "you've seen this answer", one that became new rewords it.
  - **Unknown**: from a return until a read succeeds, and after a failed read (the transport, or `readFailed`), no quiet
    line; a banner that names the reply shows only `PRACTICE_CONSEQUENCE_ONLY`, a withdrawal that names it only the new
    `WITHDRAWN_CONSEQUENCE_ONLY` (*Practice: this question no longer counts as a check.*).
  - **Scoped and coalesced** (`practice/useLessonReplyOnReturn.ts`): one read per return (events of one task share it),
    one more after a read when a return arrives while it is on its way; an answer is dropped when the serve changes
    (`generation` = the served item), when the line stops applying, or when the screen unmounts.
  - The banner rule is the desktop's own pure `lessonReplyView` (`@desktop/app/lessonReplyView`); the phone's
    `practice/lessonReplyLine.ts` adds the withdrawal message by the same rule and passes "a withdrawal on screen" as a
    banner on screen.
- **Feedback through the shared module**: verified, no change. The phone renders `helpCountLines` from
  `@desktop/app/helpReveals`, which puts `LESSON_REPLY_FEEDBACK_LINE` in place of the tutor line and of *◌ Practice with
  help.* whenever `lessonReplyPrimed` is true; Stage 2 already added the phone test
  (`src/practice/Feedback.helpReveals.test.tsx`, *a new lesson reply that made the answer practice is said in place of
  the tutor line (autoPrimed=true/false)*), passing here. The phone has no `AutoPrimedNote`-like surface (no "already
  shown" or percentage line in `src/practice`).
- **Shared copy** (`apps/learnloop-tauri/src/copy/lessonReplies.ts`): `READ_IT_ON_YOUR_DESKTOP`,
  `lessonNewReplyOnDesktopLine(title)` and `WITHDRAWN_CONSEQUENCE_ONLY`, all in `LESSON_REPLY_SENTENCES` (so the
  desktop's deny-list test checks them). `PhoneOpenLessonDto` gains `newReply?: boolean` (`api/dto.ts`).

## Tests

Phone vitest (`npx vitest run <paths> --maxWorkers=4`), explicit paths.

| §9 test, or the case it mirrors from the desktop | file | |
|---|---|---|
| *a new reply says read it on your desktop* | `src/today/OpenLessons.newReply.test.tsx` | pass |
| *held or being read again keeps the neutral line* | same | pass |
| a reply already had on screen, or one that cannot be judged, keeps the ordinary line | same | pass |
| a failed read again says nothing, until a read succeeds | same | pass |
| an answer read before a later return is not shown: the read after it decides (stale result, coalesced) | same | pass |
| Today shown again over a cached answer reads it again first, once (fails with the remount read removed: checked) | same | pass |
| *the question line has no name and no button and is read again on foreground* | `src/practice/Question.lessonReply.test.tsx` | pass |
| a reply that became new while the phone was away makes the line appear on return | same | pass |
| one return is one read; a return during it gets one more after it (fails without the coalescing: checked) | same | pass |
| says nothing while the read is on its way, and through failed reads (transport, `readFailed`) until one succeeds (fails with `unknown` forced false: checked) | same | pass |
| under the reworded Check once banner no second line; banner and line refresh together both ways; consequence only while unknown | same | pass |
| under the reworded withdrawn check's message no second line; message and line refresh together both ways; consequence only while unknown (fails without the withdrawal counting as on screen: checked) | same | pass |
| another eligibility message is left as served, the quiet line beside it | same | pass |
| no line and no re-read on a held item, the randomized check (fails without the `noHelp` guard: checked), a check on your own, a cold Check once, teach-back, a short check the phone answers | same | pass |
| an answer asked for an earlier serve is dropped | same | pass |
| feedback: the lesson line through the shared module | `src/practice/Feedback.helpReveals.test.tsx` (Stage 2's) | pass |

Python, through the real phone host (`tests/test_lesson_reply_phone_host.py`):

| test | |
|---|---|
| `test_no_new_reply_flag_for_a_held_lesson_through_the_phone_host` (§9's shape test: only title, held, newReply; held = `{title: None, held: True, newReply: False}`; an opened and an unjudged lesson false, a new one true; no lesson ids) | pass |
| `test_a_stray_new_reply_on_a_held_lesson_is_forced_off_before_it_reaches_the_phone` | pass |
| `test_the_question_screens_reread_through_the_phone_host_is_read_only_and_protected` (short and retry safe; true for an unopened reply sufficient alone; names no lesson; writes nothing but `mobile_request_log`, the host's own request log, checked by diffing every table; false for the randomized check under the phone's origin, not vacuous: checked; false while an inline check is open; a path parameter refused 422) | pass |

Runs:

- Phone: all 52 test files: 570 passed. `npm run typecheck`: clean.
- Desktop: `copy/denyList`, `app/helpReveals.lessonReply`, `screens/PracticeScreen.lessonReply`,
  `screens/today/ContinueLessonCard.newReply`, `screens/today/TodayPlace`, `app/useReadAgainOnReturn`: 626 passed.
  `npm run typecheck`: clean.
- Python, `-n 2`, memory-capped: `test_mobile_phone_contract.py`, `test_mobile_allowlist.py`,
  `test_mobile_meta_timing.py`, `test_teacher_te2_sidecar.py`, `test_check_open_door_census.py`: 436 passed; the lesson-reply,
  lesson-list, desktop RPC contract, test layout, public-tip guard, mobile RPC/auth/coexistence/two-process/doctor/
  handoff, LS1b and both lesson-step censuses: 295 passed; `test_lesson_reply_phone_host.py`: 3 passed.
  `scripts/affected_tests.py --files` over the changed Python and golden paths selects 67 files; the 66 besides the
  identity pins ran in four chunks with `-m "not arc_close"`: 1,865 passed (686, 290, 491, 398), no failure.
- Alone: `test_identity_pins.py` 376 passed (after the bump), `test_architecture.py` 18 passed,
  `test_structure_ratchets.py` 3 passed. `lint-imports --no-cache`: 56 kept. `ruff check`: clean.

## Not done, not verified

- Not run on a phone, in the built PWA or against the live phone host (not touched). The foreground re-read is
  verified in jsdom with synthetic `focus` and `visibilitychange` events.
- **The installed PWA reports stale until rebuilt**: the allowlist digest changed by design (identity site B10's stated
  consequence). The PWA build was not run here.
- One read per return holds for events of one task; a real browser fires `visibilitychange` and `focus` as separate
  tasks, so a return can make a read and one trailing read (the desktop's hook behaves the same).
- Within one question screen a new serve happens only after a failed load (the screen is keyed per item and remounts
  for a new one), so the `generation` scoping is a guard; the stale-answer test exercises the remount.
- The phone's `newReply` is false for a lesson whose screen records no intervals (Stage 1's shape), so the phone cannot
  tell "not judged" from "opened"; both show the ordinary line, so nothing is lost on screen.
- The TUI (§12) was not looked at.

## Found in the design or the earlier stages

- **The phone's shared hook could not be the desktop's.** `useReadAgainOnReturn` imports `screens/lessonActivity.ts`,
  whose imports reach `api/client.ts` and Tauri (through `reader/useReaderVisit` and `reader/activity`), which the
  phone's import walk forbids. The phone has its own small hook with the same rules minus the wait for a closed lesson
  screen's intervals (the phone records none).
- **§5.2 / §5.5 do not say what the withdrawn check's message says while unknown.** The desktop never shows that
  message, so Stage 2 had no consequence-only form for it; added `WITHDRAWN_CONSEQUENCE_ONLY`.
- **A stale cached Today answer could announce a reply already read.** The phone's open-lessons read revalidated a
  cached answer on remount while showing it; harmless for the title before (the file's own rule only covered
  invalidations), not for a new-reply claim. Fixed as above; it also makes the title neutral for that moment.
- **The brief's "generated contract, not a pin"** is true of `phoneMethods.ts`, `retryPolicy.json` and the contract
  JSON, but the same addition necessarily moves identity pin B10 (bumped with approval, above).
- **Stage 2's `dto.ts`**: the doc comment of `PhoneOpenLessonDto` had slid onto the new `LessonReplyLineDto`; moved
  back.
- §9 names `phoneMethods.ts` only; the regeneration also writes `retryPolicy.json`, and the request contract
  (`contract/<method>.json`) is a second generated file, written by the phone's own `contract.test.ts`.
