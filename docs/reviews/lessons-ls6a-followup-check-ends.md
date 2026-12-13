# LS6a follow-up: what ended each check on your own (record)

Branch `lessons/ls6a-followup-check-ends`, stacked on the unopened-lesson-reply backend and desktop stages
([stage 1](lessons-ls6a-followup-stage1.md), [stage 2](lessons-ls6a-followup-stage2.md)). Design:
[lessons-ls6a-followup-design.md](lessons-ls6a-followup-design.md) §1.1, §4, §6.2, §6.5 and §11 Q6. Owner decision of
Dec 13, Q6 option (c): from now on, record what ended each check on your own before any attempt, so a later reader can
say which rule ended it, which rows it counted and whether lesson replies the learner had not opened alone decided it.
**Recording only**: no decision, admission, disposition, serve or withdrawal changed, and a failure of the recording
never fails or alters the end it describes.

## Why

The worker, a door and the serving build stored the same reason (`answer_shown_since`) for three different branches of
the exposure rule in `attempts.delayed_check_exposure.topic_exposure` (a row on the check's own item; topic rows summed
against the threshold; after the lesson's close, any reveal row on the learning object) and stored none of the rows. A
door stored no detail at all. A certification probe's withdrawal only expired its task. So nobody could say how much
cold-check evidence each rule costs, why a given check vanished, or whether a reply the learner had not opened ended it.
Facts not recorded at the decision cannot be recovered (routine rows lapse, verdicts arrive later, the decision's
instant is stored nowhere else).

## One record shape

Every writer writes one row in the existing `decision_records` table through `learnloop.provenance` (no new table, no
new JSON on the events, no migration). The builders and the one write path are in
`src/learnloop/attempts/check_end_records.py`.

| Column | Value |
|---|---|
| `kind` | `check_end` |
| `status` | `withdrawn` |
| `subject_kind`, `subject_id` | `item`, the check's item id (`provenance.ref`: hashed only if it is not a code) |
| `decided_by` | the writer: `worker`, `door`, `serving_build`, `screen_at_serve`, `screen_at_close`, `certification_withdrawal` |
| `rule` | the rule code the end stored (the event's reason, the screen's gate, the withdrawal's reason) |
| `detail_table`, `detail_id` | `lesson_delayed_checks` and the end's own `exposed`/`missing` event id; for a certification probe `followup_tasks` and the task id |
| `facts` | ids, numbers and codes only (below) |
| `versions` | `algorithm_version` where the writer holds it |
| `error_type`, `error_where` | set when the reading failed (the end stood; the record names no rows) |

**Where the module lives, and why there.** A first-level root module is forbidden by the structure ratchet
(`first_level_root_modules` is at its golden). Every writer may import `learnloop.attempts` under the import-linter
contracts: `scheduling` (the worker, the doors, the serving build) and `teacher` (the screens) already import it,
`diagnosis.remediation` (the cold lane) already imports `attempts.coldness_receipt`, and `daily_plan` may too. `db` was
the other candidate, but the builders are domain records, not storage. The module imports only `learnloop.provenance`,
so it joins no import cycle (`largest_import_component` and `modules_in_an_import_cycle` are at their goldens and did
not move). The readings it summarises are taken by its callers (which already import the exposure rule) and handed in.

**The replay closure.** The module is a declared record writer in `tests/test_provenance.py` (`_RECORD_WRITERS`, with
its proof: only live ends write it; a rebuild ends no check), and the runtime test counts its writes during a live
rebuild: zero. `tests/test_check_end_records.py::test_a_rebuild_writes_no_end_record_and_keeps_them` checks the same on
a vault with an end.

**Ids.** Records and traces draw from provenance's own stream (`ids.UlidStream`), never `ids.new_ulid`, whose next value
is the router's decision id and draw seed: `test_writing_a_record_draws_no_id_from_the_decisions_stream`. The end's event
id is read back (one indexed lookup in the same transaction), not minted ahead, so no extra id is drawn anywhere.
`tests/test_pinned_draws.py` passes unchanged.

## What each writer stores

All facts of a lesson's check carry `lesson`, `node`, `learning_object`; `causes` is a sorted tuple of cause classes
(below).

| Writer | Where (code) | Rule codes | Facts |
|---|---|---|---|
| `worker` | `scheduling.lesson_delayed.record_exposures` | `answer_shown_since`, `retaught_since` | `at`, `since`, `lesson_end`; `holding` (every branch that holds, in the rule's order: `own_item`, `topic`, `after_close`, `retaught`); per branch the counted ids (`own_item`, `topic`, `after_close`: reveal rows and verdict stand-ins; `retaught`: other lessons' check ids), each capped at `provenance.MAX_ALTERNATIVES` with `<branch>_overflow`; `topic_total`; `verdicts` (verdict ids applied, capped likewise); `agrees` (the reading's first holding branch is the stored reason); `causes` |
| `door` | `scheduling.lesson_delayed.serve_refusal` (its event still stores no detail; the record is where the cause lives) | as the worker | as the worker |
| `serving_build` | `scheduling.lesson_delayed_serve._publish`, exposure branch | as the worker | as the worker |
| `serving_build` | `_publish`, a claimed check whose lesson went on (`lesson_went_on_before_publication`) | `lesson_went_on_before_publication` | `at`, `claimed_turn` (the claim's `screened_at_turn`), `latest_turn`, `causes = [lesson_reply]` |
| `screen_at_serve` | `teacher.delayed_generated._screen_and_commit` with `at_turn` (`exposed`) | the gate: `restates_lesson`, `same_as_lesson_check`, `answer_shown`, `screen_uncertain` | `at`, `turn_read`, `last_passing_turn` (from `lesson_delayed_screens`), the receipt's numbers and codes only (`screen_version`, `question_overlap`, `threshold`, `lineage_n`, `check_overlap`, `solution_gives_answer`, `reveal_overlap`, `reveal_leaks`, `key_measurable`, `shared_objects_n`; never the lineage keys or shared objects themselves), `causes` |
| `screen_at_close` | the same, without `at_turn` (`missing`): the close's screen and a question written after the close | as above | as above, `turn_read` = the lesson's latest turn as the screen ran (the close screens before its own last turns are written); no `last_passing_turn` |
| `certification_withdrawal` | `diagnosis.remediation.withdraw_cold_measurement`, the branch that is not a repair cold retry | `cold_check_answer_shown`, `cold_check_practised_since_scheduled` | the serve-eligibility record's facts (`verdict`, `request`, `until`, `window_until`, `reveal_total`, `primed`, `tasks`, `retimed`, `task_withdrawals`) plus `at` (the decision's), `reveal_events` (every id, capped with overflow), `task`, `task_kind`, `causes` |

**How the exposure writers take the reading.** The decision is unchanged: it still comes from `exposure_since` →
`topic_exposure`. Where it finds the check exposed, the writer reads the rule once more at the same instant with Stage
1's `exposure_reading` (`lesson_delayed.exposure_end`), reads the counted rows' kinds by id, and builds the record; the
worker and a door do this before the end's transaction (the reading never lengthens a write lock), the serving build
inside its existing transaction. The record is written in the end's transaction, only when the end's event was
written by this writer (a racing writer that finds the event already there writes no second record). A reading that
raises gives a record with `error_type`/`error_where` and the end stands
(`test_a_failed_reading_still_ends_the_check_and_records_the_error`); a record that cannot be built or written is
dropped and the end stands (`test_a_record_that_cannot_be_written_never_changes_the_end`).

**The certification record's shape.** The plan's `serve_eligibility` builder moved to the record module
(`check_end_records.serve_eligibility`, with `eligibility_facts`); `daily_plan.plan_records.serve_eligibility` delegates
with the plan's own cap (`IDS_KEPT`), so the plan's records are byte-for-byte as before
(`test_the_plans_serve_eligibility_record_is_unchanged_by_the_move`). The cold lane may not import the plan
(`evidence-never-reaches-the-daily-plan`), which is why the builder moved.

**Cause classes.** A pure function of the counted rows' `source_kind`/`basis` and the rule (`cause_classes`), only for
kinds that occur in the code: `lesson_reply` (basis `lesson:<id>`; and a screen's or a publication's lesson text),
`tutor_answer` (a tutor answer outside a lesson, or a verdict standing in for one), `reader_passage` (`source_review`
outside a lesson: cited spans, compared sources, an inline check's opened veil), `feedback_display` (`answer_display`:
the plain feedback, a self-grade disclosure, the TUI's worked answer), `repair` (`repair_display`), `help` (bases
`hint:`, `workbench_hint:`, `figure:`, `compare_methods:`), `re_teaching` (another lesson's check), `screen_limit`
(`screen_uncertain`), `lineage` and `lesson_reply` for `restates_lesson` (by the receipt's lineage and word overlap),
`own_check` (`same_as_lesson_check`), `practised` (`cold_check_practised_since_scheduled`), and `unclassified` for a row
kind a later writer adds. `guided_redo` is in the reveal ledger's CHECK but nothing writes it, and expiry is not among
these writers, so neither has a class. The record stores the ids, not a "decided by unopened replies" verdict: a report
re-attributes from the ids, the rows' amounts and the openings at `at` (`db.lesson_replies`), whatever "opened" comes
to mean.

## The first failing turn of a screen: not built (left for a follow-up)

The brief asked, for a screen's refusal, for the earliest lesson turn whose journal prefix the same screen refuses,
computed after the end commits, outside the lesson step's lock. I built the screen's end record (above: `turn_read`,
`last_passing_turn`, the measures) and left the prefix search, as the brief allowed when it proves contorted:

- **Where it would run.** A screen at serve runs in three places: the check's job (`followup_run.lesson_delayed`, under
  the lesson lock shared), a lesson step's admission drain (`teacher.delayed_drain`, called from
  `teacher.service._repay_at_admission` under the step's exclusive lock, whose token the drain never sees), and at the
  close (`delayed_generated.at_close`, inside the close's transaction, on the receipt's frozen inputs rather than the
  journal). Running "after the end commits, never under the step's lock, with the same vault view" needs a hook after
  each of those, the drain's after the step lock's release two calls up; and the close's screen reads receipt inputs
  that a journal prefix does not reproduce (its recap, its frozen shown and minted items).
- **The screen is not monotone in the journal prefix.** Checked measure by measure (`teacher.delayed_generated.screen`
  and its inputs, `teacher.displays.screen_inputs`):
  - monotone when every input only grows and the texts only append: the joined text's word pairs
    (`teacher.delayed.question_overlap`: the share of the question's pairs the text contains), lineage, the lesson's
    check prompts and solutions, `tutor_qa.answer_leak_overlap` (a normalised substring, else the share of the key's
    tokens; both only grow on an appended text), `span_answer_overlap`'s short-answer run, `span_leaks_expected` per
    text and on the joined text, and the shared bracketed objects;
  - `span_answer_measurable` depends on the key alone, so an unmeasurable key is refused on an empty journal: its first
    failing turn would be 0 (`test_an_unmeasurable_key_is_refused_on_an_empty_journal`);
  - **not monotone**: the screen's texts are everything displayed, then the cited passages (`displays.taught`), then the
    served probes' questions, so a later turn's text lands between earlier text and an earlier passage, and the word
    pairs, key substrings and objects that ran across that join are gone. A prefix can refuse and a longer one pass
    (`test_a_passage_placed_after_the_displayed_texts_can_make_a_later_journal_pass`). A later read can also replace a
    passage's text for the same alias (`SourceBook.passages.update`).
  - Pinned: `test_the_screens_refusal_is_monotone_when_every_input_only_grows_and_its_texts_only_append` (600 seeded
    cases, more than 100 refusals).
  So a bisection would have to record `unknown` whenever a probe passes after an earlier one failed, and could miss a
  non-monotone stretch it never probes; a linear scan costs one screen (and one rebuild of the screen inputs over every
  vault item) per turn.
- **What the record already tells apart.** `last_passing_turn < turn_read` says the check passed at an earlier turn of
  the same lesson and failed at a later one; it does not say whether the lesson's text or the vault view (lineage, the
  lesson's check items read from current files) changed between them. A fingerprint of the screen's non-transcript
  inputs on the receipt (§6.5) would.

## What stays unknown

- **History before this lands**: no end before it has a record; the report shows those as cannot be attributed.
- **Two rare ends, out of scope**: exam reservations released for exposure; cold retries deferred past their expiry.
- **Ends that are not exposures**: a generated question lost (`question_lost`), its job refused (`missing` with the
  refusal), not written by its date, or its content gone (`content_gone`) write no `check_end` record. A repair cold
  retry's withdrawal is not recorded again: its outcome row already keeps `detail.stage`, `detail.reason`,
  `detail.reveal_event_ids` and the eligibility decision.
- **Overflowed lists**: beyond `MAX_ALTERNATIVES` (50) ids per branch only the count is kept (`<branch>_overflow`).
- **Lessons not judged**: whether a lesson reply was opened needs that lesson's screen intervals (a lesson without the
  `episodes` capability is not judged); the record keeps the ids either way.
- **A race**: the reading is taken at the same instant as the decision but after it; a row committed between them with
  a stamp at or before that instant could make the two differ, which the record shows as `agrees: false`.
- **The first failing turn** (above), and which non-transcript screen input changed between two screens.

## Read-only SQL

Against a copy or a read-only connection (`sqlite3 'file:state.sqlite?mode=ro' -cmd '.mode column'`). The month is the
decision's own instant (`facts.at`), else the record's write time.

Ends per month, by writer and rule:

```sql
SELECT substr(COALESCE(json_extract(facts_json, '$.at'), created_at), 1, 7) AS month,
       decided_by AS writer, rule, COUNT(*) AS ends
FROM decision_records
WHERE kind = 'check_end'
GROUP BY month, writer, rule
ORDER BY month, writer, rule;
```

Ends per month, by writer and holding branch (an end with two holding branches counts once under each):

```sql
SELECT substr(COALESCE(json_extract(d.facts_json, '$.at'), d.created_at), 1, 7) AS month,
       d.decided_by AS writer, b.value AS branch, COUNT(DISTINCT d.id) AS ends
FROM decision_records AS d, json_each(d.facts_json, '$.holding') AS b
WHERE d.kind = 'check_end'
GROUP BY month, writer, branch
ORDER BY month, writer, branch;
```

Ends per month, by writer and cause class (an end with two classes counts once under each):

```sql
SELECT substr(COALESCE(json_extract(d.facts_json, '$.at'), d.created_at), 1, 7) AS month,
       d.decided_by AS writer, c.value AS cause, COUNT(DISTINCT d.id) AS ends
FROM decision_records AS d, json_each(d.facts_json, '$.causes') AS c
WHERE d.kind = 'check_end'
GROUP BY month, writer, cause
ORDER BY month, writer, cause;
```

Ends per month whose only cause class is a lesson reply (the candidates a report then checks against the openings):

```sql
SELECT substr(COALESCE(json_extract(facts_json, '$.at'), created_at), 1, 7) AS month,
       decided_by AS writer, COUNT(*) AS ends
FROM decision_records
WHERE kind = 'check_end' AND json_extract(facts_json, '$.causes') = json('["lesson_reply"]')
GROUP BY month, writer
ORDER BY month, writer;
```

Records whose reading failed, or disagreed with the stored reason:

```sql
SELECT substr(created_at, 1, 7) AS month, decided_by AS writer,
       SUM(error_type IS NOT NULL) AS failed,
       SUM(COALESCE(json_extract(facts_json, '$.agrees'), 1) = 0) AS disagreed
FROM decision_records
WHERE kind = 'check_end'
GROUP BY month, writer
ORDER BY month, writer;
```

`test_the_stage_records_read_only_sql_counts_ends_by_writer_branch_and_cause` runs these five queries as written here
against ends by the worker and the cold lane. `learnloop why item:<id>` lists a check's records by subject with no
further work (`test_why_item_shows_the_records_by_subject`).

## Tests

`tests/test_check_end_records.py` (new), and beside existing tests: `tests/test_provenance.py` (the writer declared, its
rebuild count), `tests/test_lesson_steps_ls6b_census.py` (three new census sites classified: the withdrawal record and
the row-kind read `NOT_DECISION`, the moved serve-eligibility facts `LIVE` as the plan's builder was; the row-kind read
as a reader of named columns; the plan builder's old site removed, since it now delegates), and
`tests/lesson_replies_helpers.py` (Stage 1's seven reading fixtures moved there from `test_lesson_reply_priming.py`, so
both files use them without a test-to-test import). No pin, golden, snapshot or ratchet was written.

Runs (`systemd-run` scope of 4 GB, `-n 2`, `-m "not arc_close"`): `tests/test_check_end_records.py` 23 passed. The
selection by subject (every test file naming the delayed checks' ledger, the screens, the drain, the cold lane's
withdrawal, the serve-eligibility record, the decision records or `why`, plus the pinned draws, the probe router, the
replay and rebuild-equivalence tests and the layout guard: 126 files in 7 chunks): 2,865 passed, 11 skipped,
4 xfailed, no failure. Alone: `test_architecture.py` 18 passed (after the cold lane's import of the record module moved
to its top: a new function-local cross-domain edge is frozen), `test_identity_pins.py` 376 passed,
`test_lesson_steps_ls2_census.py` 9 passed. The LS6a measurement, edges, census, drain, debts and exam-finish tests and
the LS6b capture, inertness and order tests pass unchanged. `ruff check` and `lint-imports --no-cache` (56 kept) clean.
`scripts/affected_tests.py` over the changed files selects 1,058 test files (the cold lane and the scheduler are
imported nearly everywhere); the ones outside the subject selection were not run.
