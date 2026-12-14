# LS6a follow-up, Stage 4: the two report counters (record)

Branch `lessons/ls6a-followup-counters`, from the check-end records branch merged with main (`b76e636722`). Design:
[lessons-ls6a-followup-design.md](lessons-ls6a-followup-design.md) (§4, §6, §9 "Stage 4", §10); earlier records:
[stage 1](lessons-ls6a-followup-stage1.md), [stage 2](lessons-ls6a-followup-stage2.md),
[stage 3](lessons-ls6a-followup-stage3.md), [what ended each check](lessons-ls6a-followup-check-ends.md). Read-only: no
migration, no new stored fact, no decision reads the report, no pin, golden, ratchet or snapshot written.

**One deliberate change from the design.** §6.2 said the ends by the worker, a door, the serving build, a screen, a
close and a certification withdrawal "cannot be attributed", because nothing was stored. The owner has since chosen to
record them (the check-end decision records). So counter B reads those records where they exist; an end with no record
(before recording began, or a failed write) stays **cannot be attributed** and is counted as such. History is not
rebuilt.

## Built

- **`src/learnloop/teacher/lesson_reply_report.py`** (new): `report(repository)` returns `{"months", "lines"}`; the
  pure classifiers (`attempt_class`, `exposure_class`, `branch_without_unopened`, `publication_class`,
  `screen_class`, `cold_lane_class`, `before_any_attempt`, `classify`) and one shell pass of reads.
- **Wired into `teacher/report.lesson_report`** beside `cold_submissions`: the reply gains
  `lesson_replies_not_opened` (per month) and the lines follow the cold submissions' lines. `cold_report`'s docstring
  no longer says this attribution is not counted.
- **One owner of the records' SQL.** `ENDS_CTE` (the records with their month and evidence class) and
  `GENERATED_ENDS` (a generated check's ends that are not an answer's) are the text the check-end record's queries use;
  the report runs them. `test_the_stage_records_sql_opens_with_the_reports_shared_reads` holds every query in that record
  to them (whitespace aside), and `test_an_end_without_a_record_cannot_be_attributed_and_matches_the_stage_records_count`
  runs the record's last query and compares its `without_record` with the report's count.
- **"Opened through" at many instants** (`Openings`): each lesson's foreground intervals read once, sorted by start
  with a running maximum of their ends, so the latest interval started within an instant is a binary search. The
  boundary ("started within", a whole second covering its second) and the cut at the instant are both asked of
  `db.lesson_replies.opened_through` itself, on one interval at a time, so the definition stays in one place;
  `test_opened_through_for_many_instants_is_the_definitions_answer` compares it with that read on 1,000 seeded
  instants, whole-second and millisecond.
- **Census.** `tests/test_lesson_steps_ls6b_census.py` classifies the four new reader sites as `NOT_DECISION` (a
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
| decided (lessons named, as a set) | `attempt_debug_payloads`: every recorded route (`lesson_reply_priming`, `delayed_priming`) says `decided`; the lessons are the union of their `lessons` |
| primed for other reasons | either recorded route says `not_decided` (it primed without the unopened rows, whatever the other says) |
| unknown | a recorded route says `unknown`, or is malformed |
| primed by help or by choice | no route recorded, no numeric `auto_primed_reveal_total`, and no `exposed` event recorded at this answer (`lesson_delayed_checks.detail_json.attempt_id`): no rule primed it, so the learner's flag, a disclosure or worked help did |
| cannot be attributed (from before this was recorded) | no route recorded but a door total, or an `exposed` event this answer recorded; or no payload row |
| not counted (`not_live`) | the filter above |

Deduplicated by attempt id. Month: the attempt's `created_at`.

## Counter B: checks on your own ended by such a reply before any answer

Candidates are the ends themselves, never filtered by lesson reveals: `causal_cold_outcomes` with the withdrawn cold
retry's outcome and `detail.stage` `serve`/`submit`; every generated check end in `GENERATED_ENDS`; every
`certification_withdrawal` record. Deduplicated by follow-up task, or by generated check (lesson, node, purpose).
Months: the end event's (a generated check, as the record's last query counts them), the outcome's (a cold retry), the
decision's `at` (a certification record).

**Before any answer.** No attempt on the check's item after its start (the task's creation; the generated check's
`ready`, else its `committed`) up to its end's second: one indexed lookup per end (`idx_practice_attempts_item_created`
prefix). An attempt in the end's own second is **unknown** (`same_second`); an earlier one is `answered_first`; both
are shown and not counted as ended before an answer. A cold retry withdrawn at `submit` (in an attempt's step) and a
generated check exposed at an answer are `at_answer`: counted with the attempts. A withdrawal for practice since the
check was set is `answered_first` by its own reason.

**"By such a reply"** (the headline): the cause that decided was lesson replies not opened as of the end's instant,
and it decided alone. Every other outcome is its own class:

| End | Decided by unopened replies when | Alone from | Classes |
|---|---|---|---|
| Repair cold retry withdrawn at serve (`cold_check_answer_shown`) | `detail.reveal_event_ids` are all ledger rows, they still give standing exposure (`serve_eligibility.submit_exposure` at `detail.eligibility.at`), and without the judged lessons' unopened rows they do not | by construction: before any answer nothing else withdraws such a check (practice since it was set needs an answer; every other hold defers) | by such a reply; not by such a reply; unknown: `stand_in` (a verdict id named), `unreadable` (a row gone, or no `at`), `not_reproduced` (the rows no longer give the decision), `not_judged` |
| Certification probe, with a record (`cold_check_answer_shown`) | the same, from `facts.reveal_events` at `facts.at` | the same | as above, and `ids_overflowed` |
| Worker, door, serving build exposure (`answer_shown_since`, `retaught_since`) | the deciding branch's ids (`facts[deciding_branch]`), read by id, no longer make it hold without the unopened lesson rows (or other lessons' unopened checks, for re-teaching): any row for a row branch, `serve_eligibility.answer_shown(...).reaches(threshold)` for the topic | `decided_alone`: true; `unknown` (the serving build, or a later read that failed); false: each branch in `also_held` asked the same question | by such a reply (alone true); by such a reply that another branch also caught through the same replies (`by_reply_others_same`); by such a reply beside another cause (`by_reply_not_alone`); by such a reply, alone unknown; not by such a reply; unknown: `not_judged`, `stand_in`, `ids_overflowed`, `unreadable` |
| Serving build, lesson went on (`lesson_went_on_before_publication`) | `causes = [lesson_reply]`, and every display turn between `claimed_turn` and `latest_turn` was saved after the lesson was last opened as of `at` | computed from the turns: any turn moves the journal, so alone only when every turn after the claim is such a display | by such a reply; beside bookkeeping turns (`by_reply_not_alone`); not by such a reply (a display was opened); `journal_advanced` (the record's own class: nothing displayed); unknown |
| Screen at serve or at the close | never | the records store no `decided_alone`, and the screen's refusal is not monotone in the lesson's text, so "the new text alone" is never established | `inputs_comparison` `same` split by the display turns between `last_passing_turn` and `turn_read` (all not opened / some opened / can't be said); `different`; `unknown` |
| Any end whose record's evidence class is `unknown:pruned` / `unknown:errored` / `unknown:missing` | never | — | unknown with that reason |
| A generated check's end with no record | never | — | **cannot be attributed** (`no_record`) |

Every recorded end also counts under its evidence class (`complete`, `ids_overflowed`, `unknown:pruned`,
`unknown:errored`, `unknown:missing`), from `ENDS_CTE`.

## The report's words

One line per month, then the limits paragraph once:

> lesson replies not opened, 2026-05: attempts: 1 counted as practice because of lesson replies not opened before them
> (lessons: les_a, les_b), 1 primed for other reasons, 1 primed by help or by choice, 1 unknown, 1 from before this was
> recorded; 1 primed outside your own practice (exams, imports, self-reports, a lesson's own checks, simulations) are
> not counted. Checks on your own ended before an answer: 1 by such a reply alone, 0 by such a reply that another of
> the rule's tests also caught (through the same replies), 0 by such a reply beside another cause that would have ended
> it, 0 by such a reply where whether it was alone is unknown, 0 by the lesson going on with nothing shown, 0 by
> something else, 0 unknown; questions their screen refused: 0 where only the lesson's text had changed since the last
> pass and none of it was opened, 0 where some of it was opened, 0 where that can't be said, 0 where other inputs had
> changed too, 0 that can't be compared with a pass; 0 cannot be attributed (no record of what ended them: from before
> this was recorded, or the record failed); 0 answered first and 0 answered in the same second as the end (unknown) are
> not counted; 0 ended at an answer are counted with the attempts; certification checks that expired without a record
> are not counted. Records: 1 complete, 0 with some rows only counted, 0 pruned, 0 with a failed read, 0 with no
> deciding evidence. The two lists can include the same check and its later answer: don't add them.
>
> "Not opened" means the lesson screen was not in the foreground, with input, after the reply was saved. It does not
> show whether the reply was read or even loaded: a reply read in a finished lesson's review, on a device whose
> activity doesn't reach this library, or just before LearnLoop closed counts as not opened, and one left on screen
> unread counts as opened. A clock change during a session can misplace intervals. Lessons opened while the episode log
> was off are not judged. Checks ended before their ends were recorded cannot be attributed. No acceptable rate has
> been set.

(Numbers illustrative.) The words live in the module beside the cold submissions' (`teacher/cold_report.py`); the
report is the owner's, not a learner surface, and no copy lint covers either.

## What stays unattributable

- Attempts primed before the record began, and every primed attempt without a payload row.
- Generated check ends with no record: before recording began, or a write that failed.
- Certification probes that expired without a record: their expiry cannot be told from an ordinary one, so they are
  not counted at all (said in the words).
- Within recorded ends: a lesson that does not record its screen's intervals; a verdict standing in for a lesson's row
  (or any stand-in in the topic's sum); ids a record only counted, unless what stays already decides; pruned, errored or
  evidence-less records.
- Ends the check-end record leaves out: exam reservations released for exposure, cold retries deferred past expiry,
  and ends that are not exposures (`question_lost`, a refused or unwritten job, `content_gone`).

## Where the recorded facts did not support a class as asked

1. **`decided_alone` is about the rule's branches, not its causes.** A row on the check's own item is also on its
   learning object, so another lesson's reply big enough to reach the topic's threshold makes both `own_item` and
   `topic` hold, and the record says `decided_alone: false` though nothing but that reply ended it (the writers' own test
   `test_the_worker_records_the_deciding_branch_and_the_later_branches_that_also_held` shows the same row in both). Read
   strictly, the headline would miss these. I kept the brief's definition for the headline (alone means the record's
   `decided_alone` is true) and added `by_reply_others_same`: the record says false, but every branch in `also_held`
   stops holding without the same unopened rows. It is shown, not folded into the headline. Whether it should count as
   "ended by such a reply" is a call for the owner.
2. **Screens record no `decided_alone`**, and the screen's refusal is not monotone in the journal, so a screen end is
   never "by such a reply"; `same` inputs split by whether the lesson's text since the last pass was opened.
3. **Lesson-went-on ends record no `decided_alone`.** It is computed from the turns after the claim (one read per
   lesson): any turn moves the journal, so a bookkeeping turn beside the reply makes it `by_reply_not_alone`. The design
   §6.2 counted it attributed when every turn after the claim was saved after the opening; this is stricter.
4. **No route recorded, and an `exposed` event at this answer**: before the record began a delayed exposure primed it,
   or the learner primed it first (nothing records which), so it is counted as cannot be attributed, never as help.
5. **Re-teaching.** The record's cause class is `re_teaching`; attribution treats another lesson's check not opened as
   of the end as such a reply (it is a lesson display), as the attempt's delayed record already does.
6. **Months differ between the queries.** The record's queries group by the decision's `at`; the report groups a
   generated check by its end event's month (so unrecorded ends have one). Writers take the record's `at` from the
   decision or from the end event, written in the same transaction, so the two months differ only for an end decided
   just before a month's turn and written after it.

## Cost

As §6.3, with the reads that exist now: one ordered read each of the primed attempts (with their payloads), the end
events, the records, the withdrawn cold retries and the checks' starts; the named rows by id in chunks of the record
cap; each lesson's foreground intervals and, for screen and lesson-went-on ends, its turns, once; one attempt lookup per
end. Whether a lesson is judged is read through `db.lesson_replies.opening` (one call for all lessons), which also
reads each judged lesson's intervals once more: twice per lesson, still per lesson. A turn range is scanned exactly per
end (no assumption that seq order is time order), bounded by the turns between that end's claim or last pass and its
end. `test_statements_and_folded_rows_grow_linearly_with_events` counts statements (`set_trace_callback`) and the rows
the folds visit (`cost`) at 10 and 200 attempts and checks over the same lessons and items: 28 statements and 60 rows
at 10, 218 and 1,010 at 200; it asserts what each further event costs at 200 is no more than the average at 10. No time
threshold.

## Tests

`tests/test_lesson_reply_report.py` (19), every case §9 names, with the brief's replacement:

| Case | Test |
|---|---|
| an attempt recorded decided is counted once, however many lessons and rows | `test_an_attempt_recorded_decided_is_counted_once_however_many_lessons_and_rows` |
| recorded not decided, help, unknown and before-the-record each shown with its count | `test_recorded_not_decided_help_unknown_before_the_record_and_other_writers_are_each_shown_with_their_count` |
| a cold retry withdrawn on unopened replies before any attempt is counted once, one attempted first is not | `test_a_cold_retry_withdrawn_on_unopened_replies_before_any_attempt_is_counted_once_and_one_attempted_first_is_not` (the real serve decision, run twice) |
| a withdrawal naming a verdict stand-in is unknown | `test_a_withdrawal_naming_a_verdict_stand_in_is_unknown` |
| an attempt in the same second as the end makes it unknown | `test_an_attempt_in_the_same_second_as_the_end_makes_it_unknown` (and one a second later does not) |
| a generated check withdrawn because its lesson went on while unopened is counted, one that went on while open is not | `test_a_generated_check_withdrawn_because_its_lesson_went_on_while_unopened_is_counted_and_one_open_is_not` (the real serving build; also bookkeeping beside it, and nothing displayed) |
| recorded ends classified from their records: alone / not alone / unknown | `test_recorded_exposure_ends_are_classified_alone_not_alone_and_unknown_from_their_records` (the real worker and serving build: alone, opened, others through the same reply, beside a tutor's answer, alone unknown, a lesson not judged) |
| screen same / different / unknown | `test_screen_refusals_are_classified_same_different_and_unknown_from_their_records` |
| journal advanced | in the lesson-went-on test |
| unrecorded ends are cannot be attributed | `test_an_end_without_a_record_cannot_be_attributed_and_matches_the_stage_records_count` |
| the evidence classes | `test_recorded_evidence_classes_are_each_shown_and_unknown_ends_say_why` |
| a check and its later primed answer appear in both lists, the words say not to add them | `test_a_check_and_its_later_primed_answer_appear_in_both_lists_and_the_words_say_not_to_add_them` |
| statements and folded rows grow linearly with events | `test_statements_and_folded_rows_grow_linearly_with_events` |
| the words state the proxy's limits | `test_the_words_state_the_proxys_limits_and_the_teacher_report_carries_them` |

Beside them: re-teaching by another lesson's unopened check, an opened reply and another row in the cold lane, a
certification record, the live-door codes, the shared SQL, and the opened-through index against the definition. Three
of the rules were broken on purpose (alone always true; "before any answer" never firing; the cold lane's
counterfactual skipped): four tests failed, and passed again with the code restored.

Runs, each inside `systemd-run --user --scope -p MemoryMax=4G -p MemorySwapMax=1G`, `-n 2`, one at a time:

- `scripts/affected_tests.py --base HEAD` (7 files) with `test_structure_ratchets.py`, `test_check_end_records.py`,
  `test_check_end_screen_records.py`, `test_lesson_reply_priming.py`, `test_lesson_replies.py`, `test_test_layout.py`:
  196 passed after the census classification (195 and the census's one unclassified-site failure before it).
- The source-scanning guards that read the tables the report reads: `test_assessment_hold_census.py`,
  `test_attempt_facts_census.py`, `test_evidence_cutoff_census.py`, `test_lesson_steps_ls6a_census.py`,
  `test_lesson_delayed_sealed_census.py`, `test_exam_protection.py`, `test_provenance.py`, `test_public_tip_guards.py`,
  `test_sqlite_file_copies.py`, `test_check_view_veil.py`, `test_followup_reserved_only.py`, `test_hint_evidence.py`,
  `test_lesson_steps_ls3.py`, `test_lesson_steps_ls2.py`, `test_mcp_runtime.py`: 234 passed.
- Alone: `test_architecture.py` 18 passed, `test_identity_pins.py` 376 passed, `test_lesson_steps_ls2_census.py` 9
  passed.
- `ruff check` clean; `lint-imports --no-cache` 56 kept, 0 broken.

## Not verified

- Runtime query plans on a real vault (no vault was opened); the attempt lookup's use of the item index was not checked
  with `EXPLAIN`.
- The report on any owner vault: no data, so no count here is real.
- The full suite and the arc-close gate (left to the landing gate).
- Whether another reader should take `by_reply_others_same` into the headline (finding 1).
