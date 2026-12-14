# LS6a follow-up, Stage 4: the two report counters (record)

Branch `lessons/ls6a-followup-counters`, from the check-end records branch merged with main (`b76e636722`). Design:
[lessons-ls6a-followup-design.md](lessons-ls6a-followup-design.md) (§4, §6, §9 "Stage 4", §10); earlier records:
[stage 1](lessons-ls6a-followup-stage1.md), [stage 2](lessons-ls6a-followup-stage2.md),
[stage 3](lessons-ls6a-followup-stage3.md), [what ended each check](lessons-ls6a-followup-check-ends.md). Read-only: no
migration, no new stored fact, no decision reads the report, no pin, golden, ratchet or snapshot written. Revision 2,
after an adversarial review (its ten findings and what changed for each are in the last section).

**One deliberate change from the design.** §6.2 said the ends by the worker, a door, the serving build, a screen, a
close and a certification withdrawal "cannot be attributed", because nothing was stored. The owner has since chosen to
record them (the check-end decision records). So counter B reads those records where they exist; an end with no record
(before recording began, or a failed write) stays **cannot be attributed** and is counted as such. History is not
rebuilt.

## Built

- **`src/learnloop/teacher/lesson_reply_report.py`** (new): `report(repository)` returns `{"months", "lines"}`; the
  pure classifiers (`help_taken`, `attempt_class`, `exposure_class`, `branch_without_unopened`, `publication_class`,
  `screen_class`, `cold_lane_class`, `answered_between`, `classify`) and one shell pass of reads.
- **Wired into `teacher/report.lesson_report`** beside `cold_submissions`: the reply gains
  `lesson_replies_not_opened` (per month) and the lines follow the cold submissions' lines. `cold_report`'s docstring
  no longer says this attribution is not counted.
- **One owner of the records' SQL.** `ENDS_CTE` (the records with their month and evidence class) and
  `GENERATED_ENDS` (a generated check's ends that are not an answer's) are the text the check-end record's queries use;
  the report runs them. `test_the_check_end_queries_open_with_the_reports_shared_reads` holds every query in that record
  to them (whitespace aside), and `test_an_end_without_a_record_cannot_be_attributed_and_matches_the_check_end_query`
  runs the record's last query and compares its `without_record` with the report's count. That holds the shared text
  and the unrecorded count together; it does not make the monthly totals agree (see "What the counts cannot show").
- **"Opened through" at many instants** (`Openings`): each lesson's foreground intervals read once, sorted by start
  with a running maximum of their ends, so the latest interval started within an instant is a binary search. The
  boundary ("started within", a whole second covering its second) and the cut at the instant are both asked of
  `db.lesson_replies.opened_through` itself, on one interval at a time, so the definition stays in one place;
  `test_opened_through_for_many_instants_is_the_definitions_answer` compares it with that read on 1,000 seeded
  instants, whole-second and millisecond.
- **What a range of a lesson's turns holds** (`Turns.span`): the turns read once per lesson, sorted by seq; counts from
  prefix sums, and the earliest and latest display stamps in the range from two sparse tables. "Not opened" holds for
  a stamp when it is after the opening and within the instant asked, both monotone in the stamp, so every display in
  a range is not opened exactly when its earliest and latest are not. `test_a_turn_range_is_answered_from_its_extremes_exactly`
  compares it with a scan on 300 seeded ranges, four openings each.
- **Census.** `tests/test_lesson_steps_ls6b_census.py` classifies the five new reader sites as `NOT_DECISION` (a
  classification list, not a golden).

## Counter A: attempts primed by a lesson reply the learner had not opened

**The live-door population.** Read from the writers (`grep` of every `evidence_origin=`, `entry_surface=`,
`attempt_type=` in `src/`): `evidence_origin = 'human'` is written by every door a learner answers through (the
sidecar's practice, workbench, pads, inline checks and queue, teach-back, the CLI and the TUI) and also by the exam
session (`entry_surface 'exam'`), exam seeding (`'exam_seeding'`, `attempt_type 'exam_evidence'`), the observation
import (`'observation'`) and the re-rung request recorded as a self-report (`'desktop_rung_variant'`, `'self_report'`);
the sitting backfill writes `attempt_type 'exam_attempt'`. Other origins: `lesson_check`, `lesson_probe` (a lesson's
own questions), `simulator`, and `unknown` (the column's default: a caller that names none; the MCP server submits
through the sidecar, which writes `human`). **Chosen filter:** `primed = 1`, `evidence_origin = 'human'`,
`attempt_type` not `exam_attempt`/`exam_evidence`/`self_report`, `entry_surface` not
`exam`/`exam_seeding`/`observation`/`desktop_rung_variant`. Everything else primed is counted as its own excluded class
(`not_live`) and named in the words. A test checks every code in the filter is a literal some module writes.

| Class | Read from |
|---|---|
| help (first, whatever a route says) | `practice_attempts.hints_used > 0`, `attempt_type = 'hinted_attempt'`, or a `help_assists` row of the attempt at a worked level (`hints.kinds.WORKED_LEVELS`): submit's own "help taken" predicate (design §4.1: a priming the learner chose is never a lesson's) |
| decided (lessons named, as a set) | `attempt_debug_payloads`: every recorded route (`lesson_reply_priming`, `delayed_priming`) says `decided`; the lessons are the union of their `lessons` |
| primed for other reasons | either recorded route says `not_decided` (it primed without the unopened rows, whatever the other says) |
| unknown | a recorded route says `unknown`, or is malformed |
| cannot be attributed | no route recorded and no help stored (a rule before the record began, including a generated check already ended whose exposure primed the answer and could record nothing more; or the learner's own priming, such as the source-review retry, which nothing stores); a missing or unreadable payload |
| not counted (`not_live`) | the filter above |

Deduplicated by attempt id. Month: the attempt's `created_at`.

**The door's fact on a hinted attempt is left as it is.** The door's rule runs on a draft with hints below worked help
(they do not prime it) and records `lesson_reply_priming` when it primes. Design §4.1 names hints, `hinted_attempt` and
worked help as chosen priming "read from the draft at the door (step 0 pins the stored predicate the report uses for
each)", and Stage 1 recorded that the door still runs and records on a hinted draft: the design puts the exclusion in
the report's stored predicate, not in the door. So only the report changed. Open, for the owner: the feedback line
reads the same recorded fact, so a hinted attempt primed by an unopened reply is told *A new lesson reply covered this
answer, so it counts as practice.*

## Counter B: checks on your own ended by such a reply before any answer

Candidates are the ends themselves, never filtered by lesson reveals: `causal_cold_outcomes` with the withdrawn cold
retry's outcome and `detail.stage` `serve`/`submit`; every generated check end in `GENERATED_ENDS`; every
`certification_withdrawal` record. Deduplicated by follow-up task, or by generated check (lesson, node, purpose).
Months: the end event's (a generated check, as the record's last query counts them), the outcome's (a cold retry), the
decision's `at`, else the task's expiry (a certification record).

**Two instants per end.** Attribution (the openings, the counterfactual) is asked at the decision's own instant: the
record's `facts.at`, a cold retry's `detail.eligibility.at`. When it is missing the end is **unknown (unreadable)**;
no other stamp stands in for it. "Before any answer" runs from the check's start to the end's own write: the
generated check's end event, the cold retry's outcome, the certification probe's task expiry (`followup_tasks.updated_at`
of the expired task, written in the withdrawal's transaction; the record's own `created_at` is the wall clock at its
write). An answer between the decision and the write was answered first.

**Before any answer.** The start is the task's creation, or the generated check's `ready`, else its `committed`. An
answer in a whole second strictly between the start's and the end's is `answered_first`; one that shares the start's
second or the end's is **unknown** (`same_second`), fractional stamps included, since which came first cannot be told
(the lifecycle counts an answer from its check's start on, `created_at >= ready_at`). Without a readable start, no
answer at all before the end still settles it and any answer leaves it unknown. Each is at most three lookups
(`answer_lookup_sql`: whole stamps against whole-second bounds, an index range on `(practice_item_id, created_at,
id)`; the seconds are compared in Python). A cold retry withdrawn at `submit` (in an attempt's step) and a generated
check exposed at an answer are `at_answer`: counted with the attempts. A withdrawal for practice since the check was
set is `answered_first` by its own reason.

**"Answered" is by when the answer happened, not when it became known.** The lookup reads `created_at`, not the
router objective's availability predicate (`attempt_time_sql` / `known_at`, `COALESCE(received_at, created_at)`), and
is named with its reason on `tests/test_ro1_availability_reads.py`'s `OCCURRENCE_TIME_READS`. Why: "answered first" asks
whether the learner had already answered the check's item while it stood, and the check's own rules read an answer by
occurrence (a generated check is answered by an attempt at or after its `ready`, `created_at >= ready_at`; the cold
lane withdraws a check practised since it was set by the last attempt's `created_at`). An answer sat before the end and
imported after it (an exam's, `received_at` later) had already practised the item, so the end cost no cold check, and
it counts as answered first once it arrives: the count can move when such a back-dated row is imported
(`test_an_answer_that_happened_while_the_check_stood_counts_however_late_it_was_imported`). The availability time is
for decisions taken at an instant, which this report is not; it would also need the vault's switch, and
`COALESCE(received_at, created_at)` cannot be an index range on `(practice_item_id, created_at, id)`.

**"By such a reply"** (the headline): the cause that decided was lesson replies not opened as of the decision's
instant, and it decided alone (the record's `decided_alone` is true; for the cold lane, by construction). Every other
outcome is its own class:

| End | Decided by unopened replies when | Alone from | Classes |
|---|---|---|---|
| Repair cold retry withdrawn at serve (`cold_check_answer_shown`) | `detail.reveal_event_ids` are all ledger rows, they still give standing exposure (`serve_eligibility.submit_exposure` at `detail.eligibility.at`), and without the judged lessons' unopened rows they do not | by construction: before any answer nothing else withdraws such a check (practice since it was set needs an answer; every other hold defers) | by such a reply; not by such a reply; unknown: `stand_in` (a verdict id named), `unreadable` (a row gone, or no decision instant), `not_reproduced` (the rows no longer give the decision), `not_judged` |
| Certification probe, with a record (`cold_check_answer_shown`) | the same, from `facts.reveal_events` at `facts.at` | the same | as above, and `ids_overflowed` |
| Worker, door, serving build exposure (`answer_shown_since`, `retaught_since`) | the deciding branch's ids (`facts[deciding_branch]`), read by id, no longer make it hold without the unopened lesson rows (or other lessons' unopened checks, for re-teaching): any row for a row branch, `serve_eligibility.answer_shown(...).reaches(threshold)` for the topic | `decided_alone` true; `unknown` (the serving build); false: each branch in `also_held` asked the same question | by such a reply (alone true); `by_reply_same` and `by_reply_jointly` (below); by such a reply beside another cause (`by_reply_not_alone`: a branch that also held still holds without them); by such a reply, alone unknown (the record says unknown, a later read failed or was not made, or another branch's answer is unknown); not by such a reply; unknown: `not_judged`, `stand_in`, `ids_overflowed`, `unreadable` |
| Serving build, lesson went on (`lesson_went_on_before_publication`) | `causes = [lesson_reply]`, and every display turn between `claimed_turn` and `latest_turn` was saved after the lesson was last opened as of `at` | computed from the turns: any turn moves the journal, so alone only when every turn after the claim is such a display | by such a reply; beside bookkeeping turns (`by_reply_not_alone`); not by such a reply (a display was opened); `journal_advanced` (the record's own class: nothing displayed); unknown |
| Screen at serve or at the close | never | the records store no `decided_alone`, and the screen's refusal is not monotone in the lesson's text, so "the new text alone" is never established | `inputs_comparison` `same` split by the display turns between `last_passing_turn` and `turn_read` (all not opened / some opened / can't be said); `different`; `unknown` |
| Any end whose record's evidence class is `unknown:pruned` / `unknown:errored` / `unknown:missing` | never | — | unknown with that reason |
| A generated check's end with no record | never | — | **cannot be attributed** (`no_record`) |

**Outside the headline, when the record says another branch also held.** If any branch that held still holds without
unopened replies: `by_reply_not_alone`. If a later branch's read failed, or the later branches were not read
(`later_failed`, `later_branches` other than `read`): alone unknown, since that branch could have ended it on its own.
Otherwise, when every branch that held stops holding without its unopened replies, the replies each branch lost are
compared: `by_reply_same` when they are the same set in every branch and no other lesson's check is among them (those
replies account for the end); `by_reply_jointly` when the sets differ or a re-teaching check is among them (unopened
replies between them account for every branch that held, not one set of them).

Every recorded end also counts under its evidence class (`complete`, `ids_overflowed`, `unknown:pruned`,
`unknown:errored`, `unknown:missing`), from `ENDS_CTE`.

## The report's words

One line per month, then the limits paragraph once:

> lesson replies not opened, 2026-05: attempts: 1 counted as practice because of lesson replies not opened before them
> (lessons: les_a, les_b), 1 primed for other reasons, 1 primed with help taken (hints or worked help), 1 unknown, 2
> cannot be attributed (from before this was recorded, or primed by the learner's own choice, which nothing stores); 1
> primed outside your own practice (exams, imports, self-reports, a lesson's own checks, simulations) are not counted.
> Checks on your own ended before an answer: 1 by such a reply alone, 0 by such replies that also made another of the
> rule's tests hold (the same replies each time), 0 by such replies that between them made every test that held hold
> (not the same ones each time), 0 by such a reply beside another cause that would have ended it, 0 by such a reply
> where whether it was alone is unknown, 0 by the lesson going on with nothing shown, 0 by something else, 0 unknown;
> questions their screen refused: 0 where only the lesson's text had changed since the last pass and none of it was
> opened, 0 where some of it was opened, 0 where that can't be said, 0 where other inputs had changed too, 0 that can't
> be compared with a pass; 0 cannot be attributed (no record of what ended them: from before this was recorded, or the
> record failed); 0 answered first and 0 answered in the same second as the check's start or end (unknown) are not
> counted; 0 ended at an answer are counted with the attempts; certification checks that expired without a record are
> not counted. Records: 1 complete, 0 with some rows only counted, 0 pruned, 0 with a failed read, 0 with no deciding
> evidence. The two lists can include the same check and its later answer: don't add them.
>
> "Not opened" means the lesson screen was not in the foreground, with input, after the reply was saved. It does not
> show whether the reply was read or even loaded: a reply read in a finished lesson's review, on a device whose
> activity doesn't reach this library, or just before LearnLoop closed counts as not opened, and one left on screen
> unread counts as opened. A clock change during a session can misplace intervals. Lessons opened while the episode log
> was off are not judged. Checks ended before their ends were recorded cannot be attributed. Whether a reply decided is
> asked again with today's rules: the stored ids fix which rows counted, not the rule that summed them, so a later
> change to a rule can move an old count. Months are UTC months; an ended check is counted in the month it was written,
> while the record's own queries group by the decision's instant, so the two can differ at a month's turn. No
> acceptable rate has been set.

(Numbers illustrative.) The words live in the module beside the cold submissions' (`teacher/cold_report.py`); the
report is the owner's, not a learner surface, and no copy lint covers either.

## What stays unattributable

- Attempts primed with no route recorded and no help stored (before the record began, or the learner's own priming),
  and every primed attempt whose payload is missing or unreadable.
- Generated check ends with no record: before recording began, or a write that failed.
- Certification probes that expired without a record: their expiry cannot be told from an ordinary one, so they are
  not counted at all (said in the words).
- Ends without a decision instant, and ends whose check has no readable end instant.
- Within recorded ends: a lesson that does not record its screen's intervals; a verdict standing in for a lesson's row
  (or any stand-in in the topic's sum); ids a record only counted, unless what stays already decides; pruned, errored or
  evidence-less records; a later branch that failed or was not read, for whether the deciding cause was alone.
- Ends the check-end record leaves out: exam reservations released for exposure, cold retries deferred past expiry,
  and ends that are not exposures (`question_lost`, a refused or unwritten job, `content_gone`).

## What the counts cannot show

- **Counterfactuals are re-asked with today's rule code.** The topic threshold and the cold lane's standing exposure
  are code constants read now; the records do not store the rule that summed their rows, and the report does not
  dispatch on recorded versions. A later rule change (a lower threshold, a new routine-coverage rule) can move a
  historical class even though the stored ids fix which rows counted. No fitted value or vault configuration enters
  these counterfactuals today.
- **Months are UTC months** (every writer stamps UTC). The report counts a generated check in the month its end event
  was written; the check-end record's queries group by the decision's `at` (and a pruned record as month `unknown`). A
  decision at `…-11-30T23:59:59Z` written at `…-12-01T00:00:01Z` is November there and December here. The shared-text
  test holds the SQL together, not the monthly totals, the deduplication or the populations.

## Where the recorded facts did not support a class as asked

1. **`decided_alone` is about the rule's branches, not its causes.** A row on the check's own item is also on its
   learning object, so another lesson's reply big enough to reach the topic's threshold makes both `own_item` and
   `topic` hold, and the record says `decided_alone: false` though nothing but that reply ended it (the writers' own test
   `test_the_worker_records_the_deciding_branch_and_the_later_branches_that_also_held` shows the same row in both). The
   headline keeps the brief's definition (alone means the record's `decided_alone` is true). `by_reply_same` and
   `by_reply_jointly` show these ends outside it, each with what it establishes. Whether either should count as "ended
   by such a reply" is a call for the owner.
2. **Screens record no `decided_alone`**, and the screen's refusal is not monotone in the journal, so a screen end is
   never "by such a reply"; `same` inputs split by whether the lesson's text since the last pass was opened.
3. **Lesson-went-on ends record no `decided_alone`.** It is computed from the turns after the claim: any turn moves the
   journal, so a bookkeeping turn beside the reply makes it `by_reply_not_alone`. The design §6.2 counted it attributed
   when every turn after the claim was saved after the opening; this is stricter.
4. **No route recorded and no help stored** says nothing about what primed an attempt: before the record began a door
   or an ended generated check could have, and the learner's own priming (the source-review retry) is stored nowhere.
   So such an attempt cannot be attributed; "help" needs a stored help fact.
5. **Re-teaching.** The record's cause class is `re_teaching`; attribution treats another lesson's check not opened as
   of the decision as such a reply (it is a lesson display), as the attempt's delayed record already does; it makes a
   joint account `jointly`, never `same`.
6. **Certification ends have no end stamp of their own in the record**: the task's expiry stands as the end's write.

## Cost

One ordered read each of the primed attempts (with their payloads), the worked help rows, the end events, the
records, the withdrawn cold retries and the checks' starts; the named rows by id in chunks of the record cap; each
lesson's foreground intervals and, for screen and lesson-went-on ends, its turns, once, folded into sorted arrays
(intervals with a running maximum; turns with prefix counts and sparse tables of display stamps, built in n log n per
lesson); at most three index range lookups of the item's answers per end; a turn range per end is two binary searches
and two table reads. Whether a lesson is judged is read through `db.lesson_replies.opening` (one call for all lessons),
which also reads each judged lesson's intervals once more: twice per lesson.

`test_the_reports_work_grows_with_ends_answers_and_turns_never_with_their_products` puts n answers on the checks'
item (all before the checks began), n exposure ends and n screen ends on that item, and n turns in one lesson with each
screen end's range one of them, at n = 50 and 200. It counts statements (`set_trace_callback`), SQLite's own work
(`set_progress_handler`, every 100 virtual-machine steps) and the rows the report's folds visit (including the turn
tables and spans), and requires each to grow less than eightfold for a fourfold n (linear about four, n log n a
little more, a product sixteen). Measured: 313 → 1,213 statements, 457 → 1,189 progress ticks, 1,091 → 5,111 folded
rows. Checked to fail with the lookup made a `substr` scan (progress ticks 1,216 → 13,225) and with the span counted as
a scan (folded rows 3,541 → 44,911). `test_the_answer_lookup_is_an_index_range_on_the_item_and_its_stamps` asserts the
plan: `SEARCH practice_attempts USING COVERING INDEX idx_practice_attempts_item_created (practice_item_id=? AND
created_at>? AND created_at<?)`. No time threshold.

## Tests

`tests/test_lesson_reply_report.py` (29), every case §9 names, with the brief's replacement:

| Case | Test |
|---|---|
| an attempt recorded decided is counted once, however many lessons and rows | `test_an_attempt_recorded_decided_is_counted_once_however_many_lessons_and_rows` |
| recorded not decided, help, unknown and before-the-record each shown with its count | `test_recorded_not_decided_help_unknown_before_the_record_and_other_writers_are_each_shown_with_their_count` |
| a cold retry withdrawn on unopened replies before any attempt is counted once, one attempted first is not | `test_a_cold_retry_withdrawn_on_unopened_replies_before_any_attempt_is_counted_once_and_one_attempted_first_is_not` (the real serve decision, run twice) |
| a withdrawal naming a verdict stand-in is unknown | `test_a_withdrawal_naming_a_verdict_stand_in_is_unknown` |
| an attempt in the same second as the end makes it unknown | `test_an_attempt_in_the_same_second_as_the_end_makes_it_unknown`, and `test_an_answer_in_the_checks_start_second_or_its_ends_second_is_unknown_fraction_or_not` (both boundary seconds, whole and fractional; one inside is answered first; one just before the start's second counts nothing) |
| a generated check withdrawn because its lesson went on while unopened is counted, one that went on while open is not | `test_a_generated_check_withdrawn_because_its_lesson_went_on_while_unopened_is_counted_and_one_open_is_not` (the real serving build; also bookkeeping beside it, and nothing displayed) |
| recorded ends classified from their records: alone / not alone / unknown | `test_recorded_exposure_ends_are_classified_alone_not_alone_and_unknown_from_their_records` (the real worker and serving build) |
| screen same / different / unknown | `test_screen_refusals_are_classified_same_different_and_unknown_from_their_records` |
| journal advanced | in the lesson-went-on test |
| unrecorded ends are cannot be attributed | `test_an_end_without_a_record_cannot_be_attributed_and_matches_the_check_end_query` |
| the evidence classes | `test_recorded_evidence_classes_are_each_shown_and_unknown_ends_say_why` |
| a check and its later primed answer appear in both lists, the words say not to add them | `test_a_check_and_its_later_primed_answer_appear_in_both_lists_and_the_words_say_not_to_add_them` |
| statements and folded rows grow linearly with events | `test_the_reports_work_grows_with_ends_answers_and_turns_never_with_their_products`, `test_the_answer_lookup_is_an_index_range_on_the_item_and_its_stamps`, `test_a_turn_range_is_answered_from_its_extremes_exactly` |
| the words state the proxy's limits | `test_the_words_state_the_proxys_limits_and_the_teacher_report_carries_them` |

The review's scenarios, one test each: a hinted attempt the door recorded decided is help
(`test_an_attempt_with_a_hint_is_help_even_when_the_door_recorded_a_lesson_reply_deciding_it`), and worked help stored
for the attempt is help (`test_worked_help_stored_for_the_attempt_is_help`); an answer between the decision and the
end's write was answered first (`test_an_answer_between_the_decision_and_the_ends_write_was_answered_first`); the
boundary seconds (above); no route on an answer to a check ended earlier, and an unreadable payload, cannot be
attributed (`test_no_route_on_an_answer_to_a_check_ended_earlier_or_an_unreadable_payload_cannot_be_attributed`); the
cost (above); a missing decision instant on a cold retry and on a certification record is unknown
(`test_a_missing_decision_instant_is_unknown_never_another_stamp`); a later branch whose read failed leaves alone
unknown (`test_a_later_branch_whose_read_failed_leaves_whether_it_was_alone_unknown`); different unopened replies behind
each branch are joint, not the same
(`test_different_unopened_replies_behind_each_branch_account_for_it_jointly_not_as_the_same_ones`, the real worker).

Beside them: re-teaching by another lesson's unopened check, an opened reply and another row in the cold lane, a
certification record, the live-door codes, the shared SQL, and the opened-through index against the definition. Rules
broken on purpose: alone always true, "before any answer" never firing and the cold lane's counterfactual skipped (four
tests failed); the lookup made a scan and the span made a scan (the cost test failed each time). All pass with the code
restored.

Runs (revision 2), each inside `systemd-run --user --scope -p MemoryMax=4G -p MemorySwapMax=1G`, `-n 2`, one at a time:

- `scripts/affected_tests.py --base HEAD` (6 files) with `test_structure_ratchets.py`, `test_check_end_records.py`,
  `test_check_end_screen_records.py`, `test_lesson_reply_priming.py`, `test_lesson_replies.py`, `test_test_layout.py`,
  `test_lesson_steps_ls6b_census.py`: 188 passed after classifying the worked-help reader in the census (187 and its
  one unclassified-site failure before); the census alone again: 16 passed.
- The source-scanning guards that read the tables the report reads: `test_assessment_hold_census.py`,
  `test_attempt_facts_census.py`, `test_evidence_cutoff_census.py`, `test_lesson_steps_ls6a_census.py`,
  `test_lesson_delayed_sealed_census.py`, `test_exam_protection.py`, `test_provenance.py`, `test_public_tip_guards.py`,
  `test_sqlite_file_copies.py`, `test_check_view_veil.py`, `test_followup_reserved_only.py`, `test_hint_evidence.py`,
  `test_lesson_steps_ls3.py`, `test_lesson_steps_ls2.py`, `test_mcp_runtime.py`, `test_help_assists_schema.py`: 244
  passed.
- Alone: `test_architecture.py` 18 passed, `test_identity_pins.py` 376 passed, `test_lesson_steps_ls2_census.py` 9
  passed.
- `ruff check` clean; `lint-imports --no-cache` 56 kept, 0 broken.

## Not verified

- Runtime query plans on a real vault (no vault was opened); the lookup's plan was checked on a test vault only.
- The report on any owner vault: no data, so no count here is real.
- The full suite and the arc-close gate (left to the landing gate).
- Whether the owner wants `by_reply_same` or `by_reply_jointly` in the headline, and whether the feedback line should
  stay silent on a hinted attempt (both above).

## What the review changed (one fix round)

The adversarial review gave ten findings; each was checked in the code first, and all ten were right.

1. **Chosen help could enter the headline.** Confirmed (a hint below worked help leaves the draft unprimed, so the
   door runs and records `decided`). The report now reads `hints_used`, `attempt_type` and worked-level `help_assists`
   rows and classes such an attempt as help first. The door is unchanged: the design puts this exclusion in the report
   (above).
2. **"Before any answer" stopped at the decision.** Confirmed (`End.at` was the decision's instant). Two instants: the
   decision's for attribution, the end's own write for the boundary.
3. **The start's whole second was discarded.** Confirmed (`substr(created_at, 1, 19) > start`). An answer in the
   start's second is unknown, as in the end's; fractional stamps fall in their second.
4. **Absence read as help.** Confirmed (an answer primed by a check ended earlier records no `exposed` of its own, and
   an unreadable payload decoded as `{}`). Help needs a stored help fact; otherwise cannot be attributed.
5. **Quadratic work, and a cost test blind to it.** Confirmed (the `substr` predicates kept the index to the item; the
   turn range scanned every turn). An index range on whole stamps, sparse tables for turn ranges, and a cost test that
   counts SQLite's own steps and the turn folds over answers and ends on one item and turns in one lesson; the earlier
   claim that a turn scan was bounded by its range is withdrawn.
6. **A missing decision instant took another stamp.** Confirmed for cold retries and certification records (and the
   generated checks' screens and lesson-went-on records fell back to the event the same way). Now unknown
   (unreadable).
7. **A failed later branch could still give a confident class.** Confirmed. A later read that failed or was not made
   leaves alone unknown.
8. **"Through the same replies" was not established.** Confirmed (each branch removed its own rows; the sets were
   never compared). Split into `by_reply_same` and `by_reply_jointly`, compared by the removed ids, re-teaching always
   joint; both outside the headline, words adjusted.
9. **Counterfactuals use today's rule code.** Confirmed; no code change, stated above and in the limits paragraph.
10. **Shared SQL does not make the months agree.** Confirmed; no code change, stated above and in the limits paragraph.
