# LS6a follow-up, Stage 1: the read, the recorded fact, the RPC fields (record)

Branch `lessons/ls6a-followup-stage1`, from `origin/main` at `1d282203cc`. Design:
[lessons-ls6a-followup-design.md](lessons-ls6a-followup-design.md) (§9 "Stage 1"; §3, §4, §5, §7). Stage 0 (the tracker
drain) is on main. Stages 2 to 4 (desktop, phone, counters) are not in this stage. Owner decisions of Dec 13: Q1 to Q5
take the design's defaults; Q6 (recording what ended a check before its answer) is not built here.

## Step 0 (before building)

### Does any pin, golden, replay or rebuild-equivalence check cover the debug payload's keys or the draft's dump?

- **The debug payload's keys: yes, for the attempts in two goldens.** `tests/test_grade_application_golden.py`
  (`tests/goldens/grade_application/history.json`) records every field of every `AttemptApplication`, its
  `attempt_debug_payload` whole, live and after a rebuild; `tests/test_diagnosis_journey_golden.py`
  (`tests/fixtures/diagnosis_journey_golden.json`) dumps attempts' debug payloads too. The replay rewrites that payload
  from the replayed draft (`substrate/replay.py`). `substrate/shadow_rebuild.py` has an `answer_details` projection
  that compares `attempt_debug_payloads.payload_json` whole, but only in a snapshot taken with
  `include_calibration_effects=True` (an atomic import's before/after report); a default shadow rebuild compares
  mastery, facets and schedules only. (Corrected after Step 0: I first wrote that the shadow rebuild compares the
  payload whole by default.)
- **None of the attempts those goldens hold is primed by the door's rule.** Every one has
  `auto_primed_reveal_total: null` (88 in the grade-application golden, 48 in the diagnosis journey); the golden's
  "primed" attempt is primed by the learner. The new keys are written only where the door's rule primes, as
  `reveal_decisions.payload_reveal_facts` already adds `reveal_verdict_ids` and the rest only where verdicts were in
  force, and a replay reads them back verbatim. So the goldens do not move (checked after the change: see "Tests").
- **The draft's dump: nothing covers it.** No identity pin registers `AttemptDraft` or the debug payload
  (`tests/goldens/identity_shapes.toml` lists config, vault and AI-contract models only). `AttemptDraft` is a frozen
  dataclass and nothing dumps it whole: the three dumps the design names (`offline_review/runner.py`,
  `diagnosis/text_gaps/pipeline.py`, `practice_index/dossiers.py`) call `model_dump` on other, pydantic draft types
  (generated probe scenarios, gap item drafts, facet dossier drafts). The design's §4.2 sentence about excluding the new
  draft fields from those dumps has no object; nothing needed excluding.
- **Decision (agreed with the orchestrator):** the recording stays on the attempt's debug payload. The fallback (facts
  only in the submit response) would have applied only if a golden, replay or rebuild-equivalence check moved; none
  did. A test was added that would have caught a move: a door-primed attempt's payload, read through that
  `answer_details` projection, is equal whole before and after a rebuild, with the new keys present
  (`test_replay_carries_the_recorded_priming_facts_verbatim`; checked to fail with the replay carry removed).

Baseline before any change: `test_grade_application_golden.py`, `test_diagnosis_journey_golden.py`,
`test_rebuild_equivalence.py`, `test_replay.py`, `test_shadow_rebuild.py`, `test_reveal_verdicts.py`: 124 passed.

### `DISPLAY_ACTIONS`

Every lesson turn is written by `db.stores.lessons.append_turn`, called only from `teacher/service.py` and
`teacher/probes.py`. The actions they write (an AST scan of every `action=` they pass, plus the dynamic ones: the
model's read actions, the learner's text actions and the unassessed answers kept at a close):

- **Displays** (output the screen shows that the learner did not write): `teacher_turn` (accepted only:
  `validation = "ok"`), `pose_prediction`, `pose_check`, `check_result`, `check_withdrawn`, `topic_offer`,
  `topic_refused`, `visual`, `close`, `goal_lo`, `probe_served`, `probe_result`, `probe_refused`. This is exactly the
  set `teacher.service` already called "the rows the screen shows as output" (`_LEARNER_VISIBLE` plus an accepted
  teacher turn, read by `_newer_output`); that set now lives in `learnloop.db.lesson_replies` and `teacher.service` reads
  it from there, so the two cannot drift.
- **Not displays**: `open`, `spend`, `spend_reserved`, `usage`, `turn_executed`, `results_delivered`, `write_plan`,
  `forecast`, `note_detour`, `propose_gap`, `serve_probe`, `probe_ready`, `probe_retired`, the read actions
  (`read_source`, `find_sources`, `find_practice`, `read_history`, `read_note`), `library_lookup`, `topic_requested`,
  `topic_declined`, `topic_accepted`, and the learner's own turns (`learner_reply`, `learner_stop`,
  `prediction_answer`, `check_answer`, `probe_answer`). A rejected `teacher_turn` is not a display.
- `tests/test_lesson_replies.py` scans both writers and fails on an action in neither list.

### The live doors' `evidence_origin` values

`practice_attempts.evidence_origin` (migration 161, default `'unknown'`). Written values: `human` (the sidecar's
practice and teach-back handlers, the CLI app, the TUI's practice screen, exam seeding and the exam session, the
observation import, rung-variant self-reports), `lesson_check` (`teacher.checks`), `lesson_probe` (`teacher.probes`),
`simulator`, and `unknown` (the default: any caller that sets none, the MCP server among them when it passes none).
So "written by a live door" is not one value: the exam writers and two import paths also write `human`. Counter A
(Stage 4) needs `entry_surface` or `attempt_type` beside it (exam attempts are `exam_attempt` / `exam_evidence`;
self-reports `self_report`); recorded here for that stage, nothing built on it now.

### The stored predicates for chosen help

- **A learner's priming** (the source-review retry; a disclosed self-grade whose trace changed): the sidecar builds the
  draft's `primed` from the server hint fold (`hint_fold.primed()`, which ORs the client's `primed`, a disclosure and
  worked help) before the door, so `auto_primed_draft` returns at once and records nothing. Stored: `primed = 1` and no
  numeric `auto_primed_reveal_total` in the debug payload (`reveal_decisions.recorded_primed_by` returns None).
- **Hints**: `practice_attempts.hints_used > 0`, or `attempt_type = 'hinted_attempt'`. Hints alone do not prime; the
  door's rule still runs on a hinted draft and records its fact when it primes.
- **Worked help** (a level 4-5 rung): folded into `primed` before the door (above), so it is stored the same way as a
  learner's priming; told apart only through the attempt's `help_assists` rows (`fold_row_levels`, level >= 4) by its
  submission. Stage 4 decides whether it needs to tell them apart; both are "primed by help or by choice".

### Can a top-level module import `teacher.contracts` without a cycle?

No, not from where it is needed. The attempts package must call the new reader (the door records the fact), and
`teacher` imports `attempts`; `learnloop.attempts -> learnloop.lesson_replies -> learnloop.teacher` would be a new
cycle between sibling packages, which the `frozen-cross-package-cycles` contract forbids. As §3.4 foresaw, the
predicate moved: `learnloop.db.lesson_replies.lesson_capabilities` holds it (the saved capabilities, else the accepted
teacher turn's flags), and `teacher.contracts.lesson_capabilities` calls it. `lesson_replies` imports only the clock and
the lesson store. The new module is named in the two "stays outside production" import contracts, whose tests require
every production module there.

## Built

Against each item of §9 Stage 1:

- **`learnloop/db/lesson_replies.py`** (new; first written at the package root, moved into `learnloop.db` beside the
  database's other derived reads in Stage 2's review round, because a new root module raised the structure ratchet). `opened_through` and `not_opened` hold the whole definition
  (instants, milliseconds kept, a display's whole second read as its start so a tie in it is opened); `opening` is the
  one reader (capability, then the lesson's foreground intervals); `new_reply` reads the latest display turn from the
  end. `DISPLAY_ACTIONS` / `is_display` are the list above; `lesson_capabilities` holds the predicate the teacher's
  contracts now call. One precision decision beyond §3.1: a whole-second instant *asked about* (the decision's `at`,
  which the clock truncates) covers its whole second, up to and excluding the next second, so an interval begun
  within the decision's own second counts (toward "opened", like the display rule); a stamp written with a fraction
  (`…:10.000Z`) is that exact instant, included (after review: the first version included the next second).
- **`learnloop/attempts/lesson_priming.py`** (new). `decided_by`, `sufficient`, `unopened_rows`, `door_fact` (pure);
  `at_door`, `refusal_decided`, `sufficient_alone` (read the openings; a failure gives `unknown`, keeps the words, or
  shows nothing); `payload_facts` / `replayed_facts` / `recorded_lesson_reply_primed` for the record. One refinement
  of §4.2's `unknown`: when removing the unopened rows of judged lessons already un-primes the answer it is `decided`
  even if a lesson that records no intervals also has rows among the counted ones (removing more rows can only lower
  the total); `unknown` only when it still primes and such a lesson is present.
- **The recording in `auto_primed_draft`**: where the rule primes, the draft gets `auto_primed_reveal_ids` (the ids
  of `exposure.counted`), `lesson_reply_priming` and `lesson_reply_read_at`; the debug payload gets them beside
  `auto_primed_reveal_total`, only then (`{"outcome": …, "lessons": […]}` objects, so a later stage can add fields).
  The door's record stands through the application (its second call returns at once on the primed draft).
- **Beside `primed_if_exposed`**: when the answer's reads find its generated check exposed and the learner did not
  prime the draft, the application records `delayed_priming` from `delayed_check_exposure.answer_lesson_priming`.
- **Replay carry**: the replay draft reads the four keys back from the recorded payload (`replayed_facts`), as it reads
  `auto_primed_reveal_total`.
- **The event-free delayed evaluation**, shaped as the orchestrator asked: `exposure_reading` in
  `attempts/delayed_check_exposure.py`, beside `answer_provenance`, one reading that returns every branch of the rule
  (own item; topic sum with its total; after the close; another lesson checked the topic), each with what it counted,
  every branch that holds, the other lessons' check ids, the verdict ids applied, and `at`/`since`/`lesson_end`, with
  `leave_out` (rows) and `leave_out_checks` (checks). Its first holding branch is `topic_exposure`'s reason (tested on
  seven fixtures). `topic_exposure` and `answer_provenance` are byte-for-byte unchanged. It is not wired into the
  worker, a door, the serving build or a screen.
- **`lesson.open_lessons.new_reply`**: computed in `teacher.service.open_lessons` (`newReply` on the wire, both
  shapes, since `versioned` camel-cases); the handler forces it false for a held lesson after both protection layers;
  null on the desktop when the lesson is not judged, false on the phone then.
- **`get_practice_item.lessonReplyLine`** (session serves only) and **`practice.lesson_reply_line`** (read-only;
  `practiceItemId`, optional `sessionId`), both through `learnloop_sidecar/lesson_reply_line.py`. Excluded screens:
  an assessment hold (exam items, a lesson's delayed check), teach-back, the day's randomized check (`noHelp`), a cold
  Check once, an open cold follow-up; and no line at all while an inline check is open (the goal lens may hold the
  lesson; review finding 9). A lesson's quick questions are served by another door, which carries no line.
  (Corrected in Stage 2: this record first said diagnostic short checks are too. On the desktop a short check is
  served through this same `get_practice_item`, beside `get_probe_contract`; Stage 2's review round added a read-only
  diagnostic exclusion to the serve and the re-read, `lesson_reply_line.diagnostic_presentation`.)
- **The reworded server sentences**: `intent.checks.LESSON_REPLY_PRACTICE_BANNER` replaces `PRACTICE_BANNER` on the
  serve, and `LESSON_REPLY_WITHDRAWN_MESSAGE` (first in `handlers/queue.py`, now in `lesson_reply_line.py`) replaces the withdrawn cold follow-up's "you've seen this answer"
  message, both chosen by the serve's shell (`practice._say_lesson_reply`) only when the line is true; `decide` is
  untouched. When a sentence was reworded `lessonReplyLine` is still true: the client shows the quiet line only where no
  reworded server sentence is on screen (the desktop shows the intent banner but not the eligibility message; the
  phone shows both). That is Stage 2's and 3's to render.
- **`feedback_bundle.lesson_reply_primed`** (`lessonReplyPrimed` on the wire), from the recorded facts: every recorded
  route `decided`, at least one recorded. Not said while an inline check is open, and blanked in a held attempt's
  projection (after review).
- **The refusal words**: `cold_outcomes.LESSON_REPLY_REFUSAL`, said in place of a refusal before grading
  (`cold_check_primed`, at the door) when `decided_by` holds on the refusal's own inputs; never on a resend of a
  submission already admitted (`cold_outcomes.resent()`, a new flag on the tracker). Words only.

## Tests

`tests/test_lesson_replies.py` (13) and `tests/test_lesson_reply_priming.py` (29), helpers in
`tests/lesson_replies_helpers.py`. Every test §9 names, all passing:

| §9 test | |
|---|---|
| `test_an_interval_ending_inside_the_replys_second_counts_as_opened`, `…_just_before_the_replys_second_does_not` | pass |
| `test_an_idle_or_hidden_interval_never_opens_a_lesson`, `test_an_interval_starting_after_the_moment_proves_nothing` | pass |
| `test_stamps_are_compared_as_instants_not_as_text` | pass |
| `test_an_older_lesson_is_judged_through_its_accepted_turns_capabilities`, `test_a_lesson_without_episodes_is_not_judged` | pass |
| `test_priming_that_unopened_rows_alone_tipped_is_recorded_decided`, `test_priming_that_holds_without_them_is_recorded_not_decided` | pass |
| `test_a_draft_the_learner_primed_records_nothing` | pass |
| `test_the_door_records_the_counted_ids_and_the_application_keeps_them_when_the_door_primed` | pass |
| `test_rows_arriving_during_grading_never_change_what_the_door_recorded` | pass |
| `test_a_failed_opening_read_records_unknown_and_the_answer_is_still_recorded` | pass |
| `test_a_delayed_answer_found_exposed_by_an_unopened_reply_on_a_sibling_item_is_recorded_decided` | pass |
| `test_the_committing_lessons_display_on_the_checks_own_item_counts_and_its_topic_displays_do_not` | pass |
| `test_an_answer_on_a_check_an_earlier_event_ended_records_unknown` | pass |
| `test_answer_provenance_is_unchanged_for_every_existing_caller` | pass |
| `test_replay_carries_the_recorded_priming_facts_verbatim` (and the rebuild-equivalence tests unchanged) | pass |
| `test_a_held_lesson_never_reports_a_new_reply_to_the_desktop_or_the_phone` | pass |
| `test_the_practice_line_needs_unopened_rows_sufficient_alone` | pass |
| `test_a_pending_tutor_verdict_cannot_make_the_practice_line_appear` (lesson 0.2 + tutor 0.2: no line) | pass |
| `test_no_practice_line_for_a_held_lesson_an_exam_a_short_check_or_the_randomized_check` | pass |
| `test_the_line_read_serves_nothing` | pass |
| `test_the_check_once_banner_and_the_withdrawal_message_name_a_lesson_reply_only_when_sufficient_alone` | pass |
| `test_a_refusal_before_grading_decided_by_unopened_replies_says_so_and_its_decision_record_is_unchanged` | pass |
| `test_a_resend_refused_at_its_door_keeps_the_doors_words` | pass |
| `test_feedback_uses_the_recorded_fact_including_a_delayed_only_priming` | pass |

Added beside them: the display-action census (`test_every_lesson_turn_action_is_classified_as_a_display_or_not`), the
reading's first holding branch against `topic_exposure` on seven fixtures (the orchestrator's request), the reading's
leave-out and branch list, re-teaching decided by another lesson's unopened check, an opened reply deciding nothing,
an unjudged lesson's `unknown`, an unprimed answer's payload unchanged, both routes needed, and the counterfactual
against a separately sufficient display and routine coverage.

Existing tests changed, each for a deliberate shape change: `tests/test_lesson_list_positions.py` (the phone's line now
carries `newReply`); `tests/test_lesson_steps_ls6b_census.py` (five new readers classified: the delayed reading
`SHARED`, its priming `SUB`, `lesson_priming.primed` `SHARED`, the refusal's words `SUB`, the practice line `LIVE`).
`src/learnloop_sidecar/check_door_open.py` lists the new read RPC as open. No pin, golden or snapshot was written.

**No decision, admission or disposition changed**: the LS6a measurement, edges, census, drain, debts and exam-finish
tests and the LS6b census, capture, inertness and order tests pass unchanged on the branch (they are the base's tests;
the one LS6b census change only classifies the new readers). The only refusal whose words change is a refusal before
grading decided by unopened lesson replies; its `EligibilityDecision` (reason, rows, message) and its admission are
asserted unchanged.

**Affected tests.** `scripts/affected_tests.py` against `origin/main` asks for the full suite (pyproject's import
contracts changed); over the changed `src`/`tests` files alone it selects 1,316 files (the attempt module is imported
nearly everywhere). Not the full suite: I ran 248 of them chosen by subject (reveal, priming, cold, delayed, lesson,
teacher, practice, feedback, eligibility, serializers, mobile, registry, contracts, intent, replay, rebuild, goldens,
identity, isolation, the public-tip and layout guards), in 13 chunks of 20 with `-m "not arc_close"`: 4,727 passed,
8 skipped, 1 xfailed; the 3 failures (the phone shape, the LS6b census) were fixed and rerun with the census, check
door, mobile allowlist, registry, isolation and layout tests (537 passed). Alone: `test_architecture.py` 18 passed,
`test_identity_pins.py` 376 passed, `test_lesson_steps_ls2_census.py` 9 passed. `ruff check` and
`lint-imports --no-cache` (56 kept) clean. The other ~1,070 affected files were not run here.

## Not done, not verified

- **Not in this stage**: Today's card, the practice screen's line and re-read, the feedback lines, the copy module and
  the deny-list renders (Stage 2); the phone's line, question screen and contract, and the phone allowlist entry for
  `practice.lesson_reply_line` (Stage 3: adding it to `learnloop_mobile.allowlist` regenerates `phoneMethods.ts` and
  `retryPolicy.json`, which `tests/test_mobile_phone_contract.py` holds; the method is denied to phones until then);
  the counters (Stage 4).
- The TUI reads `intent/checks.py`'s views but not `lessonReplyLine`; whether it should show the reworded banner was
  not checked (§12).
- How databases and clocks are shared across devices (§12) is still not established.
- The practice line's "sufficient alone" uses the serving session's draft for the self-grade exemption, as submit
  would; a client that re-reads without its session id gets the answer for a fresh draft (only a frozen self-grade's
  own disclosure differs, and lesson rows are never that).

## Where the design was wrong or underspecified

- §4.2: "`AttemptDraft` is dumped whole by the offline review runner, the text-gaps pipeline and the practice-index
  dossiers" is wrong: those dump other, pydantic draft types; nothing dumps `AttemptDraft`.
- §4.2 / §7: "carried verbatim by replay … otherwise the rebuild-equivalence checks would differ": a default shadow
  rebuild does not compare the payload; the goldens and the `answer_details` snapshot do.
- §3.1 leaves the precision of the instant asked about open; the decision's `at` is a whole second, read here as the
  end of that second (toward "opened").
- §4.2's `unknown` for any unjudged lesson among the counted rows is stricter than needed; refined as above.
- §5.1/§5.5: the desktop field is `newReply` on the wire, not `new_reply` (`versioned` camel-cases every reply).
- §5.2 does not say how the client tells "reworded sentence on screen" from "show the quiet line"; recorded above for
  Stages 2 and 3.

## What the adversarial review changed (one fix round)

The review of `1d282203cc..13108791bc` gave eleven findings; each was checked in the code first and all were right.

1. **The serve read the wrong DTO keys.** `practice_item_detail` is camel-cased; `_say_lesson_reply` read
   `assessment_hold` and `active_followup_kind`, so neither ever excluded the line. It now reads `assessmentHold` and
   `activeFollowupKind` (`_lesson_reply_line_from_dto`); the re-read takes the same facts from the same sources
   (`held_item`, the two cold follow-up kinds, the intent views, the randomized check). Tested on actual serves: an
   assessment hold gives no line on the serve and on the re-read.
2. **Optional reads could fail Today or a serve.** `open_lessons` reads each new-reply flag under a guard (a failure is
   `null`); the serve's whole enrichment and the re-read are guarded (a failure is no line, the serve's sentences as they
   were). Tests inject a failing read at the first look, the open-check read, the gather and the openings, and at
   Today's `new_reply`.
3. **The delayed record re-read the clock.** `primed_if_exposed` and `for_live_answer` take an optional `observed` dict
   and fill it with the instant they read (their decision is unchanged); the record evaluates at that instant, in the
   same transaction, and the after-close reader's own clock is frozen to it (`read_at`). Tested with a clock that moves
   at every read.
4. **After-close failures could look decisive.** Inside the reading the after-close rows are read once, strictly
   (`production_reveal_ids(strict=True)`), and both the branch's `holds` and its ids come from that one read; a failure
   raises and the record is `unknown`. Tested by failing that lookup.
5. **Protected feedback kept the flag.** `lessonReplyPrimed` is no longer a retained held-attempt field (a held exam
   answer's feedback blanks it) and is not said while an inline check is open (below, 9). The stored fact is unchanged.
6. **The whole second included the next one.** See "Built" above; tested at the boundary both ways.
7. **Candidates came from raw window rows.** The record's candidates are now only the rows a branch counted (the
   committing lesson's exempt displays are not), the lessons named are those of removed rows in a holding branch, and
   `unknown` needs an unjudged lesson's row or check in a holding branch. Tested with an exempt display of a lesson
   without intervals.
8. **`verdict_ids` missed the after-close branch.** The reading now adds the verdicts that branch counted and every
   admitted verdict on a display in its window.
9. **Cost.** The line no longer calls `protection_now` (a forced rebuild of the serving view). The goal lens holds a
   lesson only for the topic of a check whose inline administration is open; with none open nothing is held, so the
   line reads one indexed row (`check_administrations` open) instead. **While a check is open, no line is said, and no
   feedback flag** (working out which lessons it holds is the costly read). A serve whose item has no lesson display
   since its last attempt reads one small query and nothing more (no extra gather). Not changed: Today's new-reply read
   (about four indexed queries per open lesson that records intervals, one turn read for an older lesson without saved
   capabilities, a scan of that lesson's foreground intervals), and the delayed record's second reading of the rule
   (once per primed answer on a generated check).
10. **Replay re-serialized the facts.** The replay draft now carries the recorded keys as JSON text, present ones only,
    and writes them back as they were: a field a later writer adds survives, and nothing is synthesized for a record
    without them.
11. **Tests.** The counterfactual test uses a real verdict stand-in; the branch comparison asserts the expected reason
    and holding branches for every fixture (it had skipped the `None` cases, which hid a wrong expectation of mine: a
    sibling display after the close does expose); the replay test covers the door alone, the delayed route alone, both
    routes, a later-added field and a record without the keys; the no-write read test runs the positive path and
    compares every row of every table; added: a submission's own disclosure, the advancing clock, the after-close
    failure, protected feedback, the next-second boundary, failing reads on the serve and at Today.

After the fixes: the same subject selection plus the check-door census, mobile allowlist, registry and isolation
tests (251 files, 13 chunks, `-m "not arc_close"`): 4,754 passed, 8 skipped, 1 xfailed, no failure;
`tests/test_lesson_replies.py` 15 and `tests/test_lesson_reply_priming.py` 37 among them. Alone:
`test_architecture.py` 18, `test_identity_pins.py` 376, `test_lesson_steps_ls2_census.py` 9. `ruff` and
`lint-imports` clean. No pin, golden or snapshot written.

Census: `_checks`, `_verdicts_applied` and the line's first look are classified. No decision, admission or disposition
changed (`primed_if_exposed`'s decision is untouched; the optional `observed` argument only reports its instant).

## For Q6 (not built; what I learned about the end writers)

- The `exposed` events' `detail_json` is an open JSON object (`insert_delayed_event` dumps whatever dict it is given);
  today: the worker writes `{at: "worker"}`, the serving build `{at: "serve"}` (plus its reason), an answer
  `{attempt_id, at: "answer"}`, and a door's `serve_refusal` writes no detail at all, so that writer would need a
  detail added. Nothing here changed any of them.
- `exposure_reading` is the reading such a record would store: per branch the counted rows (and the topic total), the
  other lessons' checks, the verdict ids, `at`/`since`/`lesson_end`, and with `leave_out` the counterfactual. It needs
  only the check's (lesson, item, learning object, commitment instant), which every one of those writers holds.
- A screen's exposure would still need the fingerprint of its non-transcript inputs (§6.5); the reading does not
  cover screens.
