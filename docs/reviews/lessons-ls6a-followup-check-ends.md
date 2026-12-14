# LS6a follow-up: what ended each check on your own (record)

Branch `lessons/ls6a-followup-check-ends`, stacked on the unopened-lesson-reply backend and desktop stages
([stage 1](lessons-ls6a-followup-stage1.md), [stage 2](lessons-ls6a-followup-stage2.md)). Design:
[lessons-ls6a-followup-design.md](lessons-ls6a-followup-design.md) §1.1, §4, §6.2, §6.5 and §11 Q6. Owner decision of
Dec 13, Q6 option (c): from now on, record what ended each check on your own before any attempt, so a later reader can
say which rule ended it, which rows it counted and whether lesson replies the learner had not opened decided it.
**Recording only**: no decision, admission, disposition, serve or withdrawal changed. Revision 2, after an adversarial
review (its eight findings and what changed for each are in the last section).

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
| `facts` | ids, hashes, numbers and codes only (below); `at` is the decision's instant |
| `versions` | `algorithm_version` where the writer holds it |
| `error_type`, `error_where` | set when a read the record needs failed (the end stood; the record names no rows) |

**Where the module lives, and why there.** A first-level root module is forbidden by the structure ratchet
(`first_level_root_modules` is at its golden). Every writer may import `learnloop.attempts` under the import-linter
contracts: `scheduling` (the worker, the doors, the serving build) and `teacher` (the screens) already import it,
`diagnosis.remediation` (the cold lane) already imports `attempts.coldness_receipt`, and `daily_plan` may too. The
module imports only `learnloop.provenance`, so it joins no import cycle (`largest_import_component` and
`modules_in_an_import_cycle` are at their goldens and did not move).

**The replay closure.** The module is a declared record writer in `tests/test_provenance.py` (`_RECORD_WRITERS`), and
that file's runtime test counts its writes during a live rebuild: zero. That declaration is an exception list, not a
reachability proof, so `test_rebuild_replay_shadow_migration_and_upgrade_end_no_check_and_write_no_record` runs a
rebuild, a shadow rebuild, the migrations and an upgrade call over an **eligible, unended** check (its answer shown on
its own item): no write is attempted, no record exists and the check is not ended. (The upgrade call is to the vault's
own tag, a completed activation; an upgrade across a link runs the same projection rebuild.)

**Ids.** Records and traces draw from provenance's own stream (`ids.UlidStream`), never `ids.new_ulid`, whose next value
is the router's decision id and draw seed (`test_writing_a_record_draws_no_id_from_the_decisions_stream`). The end's
event id is read back, not minted. `tests/test_pinned_draws.py` passes unchanged.

## Recording never fails the end: what that guarantee is

The whole optional recording, argument building included, runs inside one quiet wrapper
(`check_end_records.record_quietly`; for the ledger's ends `scheduling.lesson_delayed.write_end`): an exception in it
never reaches the end's code. No writer reads the clock for the record: the exposure writers use the decision's own
instant, the screens and the lesson-went-on record take their end event's `created_at`. The insert runs in a savepoint
of the end's own transaction, so **an ordinary statement failure (a constraint, a trigger's abort, a value the table
refuses) rolls back the record alone and never changes the end**: `test_a_refused_record_leaves_every_ledger_writers_
end_committed`, `test_a_refused_certification_record_leaves_the_task_expired`, `test_a_refused_screen_record_leaves_
the_screens_end_committed` and `test_a_refused_close_screen_record_leaves_the_check_missing` make the database itself
refuse every `check_end` insert (a trigger raising `ABORT`, not a patched builder) and find each end committed. **Not
guaranteed:** a failure that aborts the whole transaction (the disk full, an I/O error) is not isolated by a savepoint;
the end goes with it, as with any other statement of that transaction. A failed write leaves no record at all, so the
records alone cannot prove every end was recorded; the last query below counts the ends without one from the ends'
own rows. No pending-record retry was built.

## What each writer stores

All facts of a lesson's check carry `lesson`, `node`, `learning_object`; `causes` is a sorted tuple of cause classes
(below).

| Writer | Where (code) | Rule codes | Facts |
|---|---|---|---|
| `worker` | `scheduling.lesson_delayed.record_exposures` | `answer_shown_since`, `retaught_since` | from the deciding read itself: `deciding_branch` (`own_item`, `topic`, `after_close` or `retaught`), `not_holding` (the branches read before it, in the rule's order, that did not hold), each read branch's ids (`own_item`, `topic`, `after_close`: reveal rows and verdict stand-ins; `retaught`: other lessons' check ids) capped at `provenance.MAX_ALTERNATIVES` with `<branch>_overflow`, `topic_total` when the topic was read, `verdicts` (capped, overflow counted), `at`, `since`, `lesson_end`, `after_close_read_at` (the instant the after-close read used), `causes`; then the branches after the deciding one, read in the same decision call: `also_held`, `did_not_hold`, their ids (capped, overflow counted), `later_failed`, `later_branches` (`read`, `failed`), and `decided_alone` (true, false or `unknown`) |
| `door` | `scheduling.lesson_delayed.serve_refusal` (its event still stores no detail; the record is where the cause lives) | as the worker | as the worker |
| `serving_build` | `scheduling.lesson_delayed_serve._publish`, exposure branch | as the worker | as the worker, except the later branches: not read under its write lock (`later_branches: not_read`, `decided_alone: unknown`) |
| `serving_build` | `_publish`, a claimed check whose lesson's journal moved (`lesson_went_on_before_publication`) | `lesson_went_on_before_publication` | `claimed_turn`, `latest_turn`, `displayed_after_claim` (whether a turn the learner is shown came after the claim), `causes`: `lesson_reply` when one did, `journal_advanced` otherwise or when that read failed |
| `screen_at_serve` | `teacher.delayed_generated._screen_and_commit` with `at_turn` (`exposed`) | the gate: `restates_lesson`, `same_as_lesson_check`, `answer_shown`, `screen_uncertain` | `turn_read`, `last_passing_turn` and `last_passing_inputs` (the check's latest passing screen, one row), `inputs` (this screen's input fingerprint), `inputs_comparison`, the receipt's numbers and codes (`screen_version`, `question_overlap`, `threshold`, `lineage_n`, `check_overlap`, `solution_gives_answer`, `reveal_overlap`, `reveal_leaks`, `key_measurable`, `shared_objects_n`; never the lineage keys or shared objects themselves), `causes` |
| `screen_at_close` | the same, without `at_turn` (`missing`): the close's screen and a question written after the close | as above | as above; `turn_read` = the lesson's latest turn as the screen ran (the close screens before its own last turns are written) |
| `certification_withdrawal` | `diagnosis.remediation.withdraw_cold_measurement`, the branch that is not a repair cold retry | `cold_check_answer_shown`, `cold_check_practised_since_scheduled` | `reveal_events` and `causes` from this task's own reason and evidence; the whole eligibility decision as context (`decision_*`: verdict, request, until, window_until, reveal_total, primed, tasks, retimed, task_withdrawals, reveal_events, each capped list with its `_overflow`); `at` (the decision's), `task`, `task_kind`; `context_reveal_events` when the rows belong to other tasks |

**The exposure writers record the decision's own evidence.** `topic_exposure` takes an optional `observed` dict and
fills it with what that very call read: each branch it evaluated, whether it held and the rows it counted (with their
kinds, already in memory). The rule, its predicates and its answer are the same with or without it
(`test_the_decision_with_its_evidence_is_the_decision_without_it_on_every_fixture`); the one difference is that, asked
for evidence, the after-close read takes the live clock once and passes it to the same reader
(`production_reveal_rows`, the rows of `production_admissibility`'s own read: admissible exactly when it finds none),
so the record names that instant. Nothing is read after the decision returns: a cause that arrives between the
decision and the record is never attributed (`test_a_cause_arriving_after_the_decision_is_not_attributed_to_it`).
`agrees` is gone: there is no later reading for it to compare.

**Did the deciding cause decide alone?** The figure this recording exists for is how many checks were ended by an
unopened lesson reply and nothing else, which is unknowable when an earlier branch decides and the later ones go unread.
So a writer about to end a check outside any transaction (the worker, a door) sets `READ_LATER` in `observed`: once a
branch decides, the same call reads the branches the rule did not need, in the rule's own way and at the decision's
instant (the after-close read at the same clock reading when it was already taken). The predicate's answer and the
deciding branch are exactly as without it
(`test_the_decision_with_its_evidence_is_the_decision_without_it_on_every_fixture` runs the rule three ways on every
fixture). A check the rule leaves cold reads nothing more, and without `observed` nothing changes at all. A later
branch whose read fails is listed in `later_failed` and the rest go on; neither the decision nor the end waits on it
(`test_a_later_branch_whose_read_fails_leaves_decided_alone_unknown_and_the_end_standing`). `decided_alone` is false as
soon as a later branch held (`test_the_worker_records_the_deciding_branch_and_the_later_branches_that_also_held`), true
when every later branch was read and none held (`test_a_committing_lessons_reply_on_the_checks_own_item_decides_alone`),
`unknown` otherwise. The serving build reads none of them: it decides under `BEGIN IMMEDIATE` (and, in a step's drain,
the lesson lock), and an exact later branch is the rule's own read of that branch's window, which the constraint "no
full materialisation under the lock" rules out; its ends say `unknown`. The record is written in the end's transaction, only by
the writer whose event was inserted.

**Bounded.** The record reuses the rows the decision already materialised; its causes are classified from their kinds
in memory. The later branches, read only by the worker and a door outside any transaction, are the rule's own reads:
the same work as the decision on a check it leaves cold, which those writers already do for every such check; their
stored ids are capped with a count, and re-teaching is read up to the cap with a `COUNT`. Beyond that, what a record
reads is bounded by the cap a record keeps: re-teaching's check ids (`LIMIT` the cap, plus a
`COUNT`; the decision itself reads only that one exists), a certification withdrawal's row kinds (at most the cap, by
id), the lesson-went-on display question (one `EXISTS`), a screen's latest passing screen (one row) and the end's event
row (one row by key). Nothing reads more under the serving build's `BEGIN IMMEDIATE` or the drain's lesson lock than
this.

**The certification record.** Its causes come from this task's own reason: a withdrawal for an answer shown takes the
decision's rows as its evidence (that decision withdraws every open cold task on the item for the same standing
exposure, so its rows are each task's), a withdrawal for practice since the check was set has none (the rows the
decision names then belong to the tasks it held, and are kept as `context_reveal_events`):
`test_mixed_certification_tasks_keep_another_tasks_rows_as_context_only`. The plan's `serve_eligibility` builder moved
to the record module (`check_end_records.serve_eligibility`, with `eligibility_facts`); `daily_plan.plan_records.
serve_eligibility` delegates with the plan's own cap and no overflow keys, so the plan's records are byte-for-byte as
before (`test_the_plans_serve_eligibility_record_is_unchanged_by_the_move`). The cold lane may not import the plan
(`evidence-never-reaches-the-daily-plan`), which is why the builder moved.

**Cause classes.** A pure function of the counted rows' `source_kind`/`basis` and the rule (`cause_classes`), only for
kinds that occur in the code: `lesson_reply` (basis `lesson:<id>`; a screen's lesson text), `tutor_answer` (a tutor
answer outside a lesson, or a verdict standing in for one), `reader_passage` (`source_review` outside a lesson),
`feedback_display` (`answer_display`), `repair` (`repair_display`), `help` (bases `hint:`, `workbench_hint:`, `figure:`,
`compare_methods:`), `re_teaching`, `screen_limit` (`screen_uncertain`), `lineage` and `lesson_reply` for
`restates_lesson` (by the receipt's lineage and word overlap), `own_check` (`same_as_lesson_check`), `practised`,
`journal_advanced` (the journal moved after a claim with no displayed turn established), and `unclassified`. The record
stores the ids, not a "decided by unopened replies" verdict: a report re-attributes from the ids, the rows' amounts and
the openings at `at` (`db.lesson_replies`). Removing unopened rows from the deciding branch shows whether they decided
that branch; `decided_alone` says whether any other branch would have ended the check anyway.

## The screens: an input fingerprint instead of a first failing turn

The screen's refusal is **not** monotone in the journal prefix, so no first failing turn is searched for (a bisection
would be unsound; the review confirmed the counterexample). Checked measure by measure: monotone when every input only
grows and the texts only append (pinned by 600 seeded cases), but the screen's texts are everything displayed, then the
cited passages (`displays.taught`), then the served probes' questions, so a later turn's text lands between earlier
text and an earlier passage and word pairs across that join disappear
(`test_a_passage_placed_after_the_displayed_texts_can_make_a_later_journal_pass`). An unmeasurable key is refused on an
empty journal (`test_an_unmeasurable_key_is_refused_on_an_empty_journal`).

Instead, **every screen, passing or not, keeps a versioned fingerprint of the inputs it compared besides the lesson's
own words** on its receipt, under `inputs` (`delayed_generated.inputs_fingerprint`, version `screen_inputs_v1`): a
content hash each of the candidate (its sealed payload), the lineage of the items the lesson showed, the lesson's own
checks' questions and solutions (the comparator), the passage and probe material (cited passages, served probes'
questions, an item's question read back from the vault: `displays.screen_material`), and the items it could not read
back, with their digest and `source` (`journal` at serve, `close` at the close, `close_receipt` for a question written
after the close). Hashes only, never text. The receipt is already stored on every screen at serve
(`lesson_delayed_screens.screen_json`), on a pass at the close (the `ready` event's detail) and on every refusal (the
`exposed`/`missing` event's detail), so no migration was needed. A refusal's record compares its fingerprint with its
latest passing screen's (`inputs_comparison`): `same` (same version and digest) means only the lesson's text differed,
so the lesson made the difference; `different` or `unknown` (no passing screen, one from before fingerprints, another
version) means the comparison cannot separate the lesson from the other inputs, never "the vault caused it".

## What stays unknown

- **History before this lands**: no end before it has a record, and screens before it have no fingerprint
  (`inputs_comparison: unknown` against such a pass).
- **Two rare ends, out of scope**: exam reservations released for exposure; cold retries deferred past their expiry.
- **Ends that are not exposures**: a generated question lost (`question_lost`), its job refused, not written by its
  date, or its content gone (`content_gone`) write no `check_end` record. A repair cold retry's withdrawal is not
  recorded again: its outcome row already keeps the reason, the reveal ids and the eligibility decision.
- **The serving build's later branches**: not read under its write lock, so its ends say `decided_alone: unknown`; a
  later branch whose read failed leaves it `unknown` too.
- **Overflowed lists**: beyond `MAX_ALTERNATIVES` (50) ids per list only the count is kept.
- **Failed writes**: no record; counted from the ends' rows for the generated checks (last query). A certification
  probe's expiry without a record cannot be told from an ordinary expiry.
- **Transaction-aborting failures**: not isolated (above).
- **Lessons not judged**: whether a lesson reply was opened needs that lesson's screen intervals.

## Retention

Maintenance clears old records' payloads (`router.payload_retention_days`, default 365). `check_end` records are now
exempt (`db.stores.provenance.PAYLOAD_KEPT_KINDS`): their facts are compact ids, hashes and codes and they are the only
account of what ended a check (`test_retention_keeps_the_end_records_facts_and_prunes_the_others`). A record pruned
before this exemption, if any, reads `{"payload_pruned": true}`; the queries count it as `unknown:pruned`.

## Read-only SQL

Against a copy or a read-only connection (`sqlite3 'file:state.sqlite?mode=ro'`). The month is the decision's own `at`;
a record without one (pruned) is month `unknown`. Every query keeps the evidence class beside its count, so nothing is
dropped or read as agreement: `complete`, `ids_overflowed` (the causes are complete, some ids are only counted),
`unknown:pruned`, `unknown:errored` (a read the record needed failed), `unknown:missing` (no deciding evidence). The
`ends` view is the same in each query. `test_the_stage_records_read_only_sql_counts_ends_and_unknowns_as_written` runs
all seven as written here.

Ends per month, by writer, rule and evidence:

```sql
WITH ends AS (
  SELECT id, decided_by AS writer, rule, facts_json,
         COALESCE(substr(json_extract(facts_json, '$.at'), 1, 7), 'unknown') AS month,
         CASE
           WHEN json_extract(facts_json, '$.payload_pruned') THEN 'unknown:pruned'
           WHEN error_type IS NOT NULL THEN 'unknown:errored'
           WHEN json_extract(facts_json, '$.evidence') = 'missing' THEN 'unknown:missing'
           WHEN EXISTS (SELECT 1 FROM json_each(facts_json) WHERE key IN ('own_item_overflow', 'topic_overflow',
                        'after_close_overflow', 'retaught_overflow', 'verdicts_overflow', 'reveal_events_overflow'))
             THEN 'ids_overflowed'
           ELSE 'complete'
         END AS evidence
  FROM decision_records WHERE kind = 'check_end')
SELECT month, writer, rule, evidence, COUNT(*) AS ends
FROM ends GROUP BY month, writer, rule, evidence ORDER BY month, writer, rule, evidence;
```

Exposure ends per month, by writer and the branch that decided:

```sql
WITH ends AS (
  SELECT id, decided_by AS writer, rule, facts_json,
         COALESCE(substr(json_extract(facts_json, '$.at'), 1, 7), 'unknown') AS month,
         CASE
           WHEN json_extract(facts_json, '$.payload_pruned') THEN 'unknown:pruned'
           WHEN error_type IS NOT NULL THEN 'unknown:errored'
           WHEN json_extract(facts_json, '$.evidence') = 'missing' THEN 'unknown:missing'
           WHEN EXISTS (SELECT 1 FROM json_each(facts_json) WHERE key IN ('own_item_overflow', 'topic_overflow',
                        'after_close_overflow', 'retaught_overflow', 'verdicts_overflow', 'reveal_events_overflow'))
             THEN 'ids_overflowed'
           ELSE 'complete'
         END AS evidence
  FROM decision_records WHERE kind = 'check_end')
SELECT month, writer, COALESCE(json_extract(facts_json, '$.deciding_branch'), 'unknown') AS branch, evidence,
       COUNT(*) AS ends
FROM ends
WHERE writer IN ('worker', 'door', 'serving_build') AND rule IN ('answer_shown_since', 'retaught_since')
GROUP BY month, writer, branch, evidence ORDER BY month, writer, branch, evidence;
```

Ends per month, by writer and cause class (an end with two classes counts once under each; an end with no classes
counts once as `unknown`):

```sql
WITH ends AS (
  SELECT id, decided_by AS writer, rule, facts_json,
         COALESCE(substr(json_extract(facts_json, '$.at'), 1, 7), 'unknown') AS month,
         CASE
           WHEN json_extract(facts_json, '$.payload_pruned') THEN 'unknown:pruned'
           WHEN error_type IS NOT NULL THEN 'unknown:errored'
           WHEN json_extract(facts_json, '$.evidence') = 'missing' THEN 'unknown:missing'
           WHEN EXISTS (SELECT 1 FROM json_each(facts_json) WHERE key IN ('own_item_overflow', 'topic_overflow',
                        'after_close_overflow', 'retaught_overflow', 'verdicts_overflow', 'reveal_events_overflow'))
             THEN 'ids_overflowed'
           ELSE 'complete'
         END AS evidence
  FROM decision_records WHERE kind = 'check_end')
SELECT month, writer, COALESCE(c.value, 'unknown') AS cause, evidence, COUNT(DISTINCT ends.id) AS ends
FROM ends LEFT JOIN json_each(ends.facts_json, '$.causes') AS c ON 1
GROUP BY month, writer, cause, evidence ORDER BY month, writer, cause, evidence;
```

Ends per month whose only cause class is a lesson reply (the candidates a report checks against the openings), beside
every end whose causes are unknown:

```sql
WITH ends AS (
  SELECT id, decided_by AS writer, rule, facts_json,
         COALESCE(substr(json_extract(facts_json, '$.at'), 1, 7), 'unknown') AS month,
         CASE
           WHEN json_extract(facts_json, '$.payload_pruned') THEN 'unknown:pruned'
           WHEN error_type IS NOT NULL THEN 'unknown:errored'
           WHEN json_extract(facts_json, '$.evidence') = 'missing' THEN 'unknown:missing'
           WHEN EXISTS (SELECT 1 FROM json_each(facts_json) WHERE key IN ('own_item_overflow', 'topic_overflow',
                        'after_close_overflow', 'retaught_overflow', 'verdicts_overflow', 'reveal_events_overflow'))
             THEN 'ids_overflowed'
           ELSE 'complete'
         END AS evidence
  FROM decision_records WHERE kind = 'check_end')
SELECT month, writer, evidence, COUNT(*) AS ends
FROM ends
WHERE json_extract(facts_json, '$.causes') = json('["lesson_reply"]') OR evidence LIKE 'unknown:%'
GROUP BY month, writer, evidence ORDER BY month, writer, evidence;
```

Exposure ends per month decided by a lesson reply, by whether that cause decided alone (`alone`: every later branch
read and none held; `not_alone`: one held; `unknown`: a later read failed, or the serving build did not read them),
beside every exposure end whose causes are unknown. "Ended by a lesson reply and nothing else" is the `alone` row,
before asking which of its rows were unopened:

```sql
WITH ends AS (
  SELECT id, decided_by AS writer, rule, facts_json,
         COALESCE(substr(json_extract(facts_json, '$.at'), 1, 7), 'unknown') AS month,
         CASE
           WHEN json_extract(facts_json, '$.payload_pruned') THEN 'unknown:pruned'
           WHEN error_type IS NOT NULL THEN 'unknown:errored'
           WHEN json_extract(facts_json, '$.evidence') = 'missing' THEN 'unknown:missing'
           WHEN EXISTS (SELECT 1 FROM json_each(facts_json) WHERE key IN ('own_item_overflow', 'topic_overflow',
                        'after_close_overflow', 'retaught_overflow', 'verdicts_overflow', 'reveal_events_overflow'))
             THEN 'ids_overflowed'
           ELSE 'complete'
         END AS evidence
  FROM decision_records WHERE kind = 'check_end')
SELECT month, writer,
       CASE json_extract(facts_json, '$.decided_alone') WHEN 1 THEN 'alone' WHEN 0 THEN 'not_alone' ELSE 'unknown' END
         AS alone,
       evidence, COUNT(*) AS ends
FROM ends
WHERE writer IN ('worker', 'door', 'serving_build') AND rule IN ('answer_shown_since', 'retaught_since')
  AND (json_extract(facts_json, '$.causes') = json('["lesson_reply"]') OR evidence LIKE 'unknown:%')
GROUP BY month, writer, alone, evidence ORDER BY month, writer, alone, evidence;
```

Screen refusals per month, by writer and how their inputs compare with the latest pass:

```sql
WITH ends AS (
  SELECT id, decided_by AS writer, rule, facts_json,
         COALESCE(substr(json_extract(facts_json, '$.at'), 1, 7), 'unknown') AS month,
         CASE
           WHEN json_extract(facts_json, '$.payload_pruned') THEN 'unknown:pruned'
           WHEN error_type IS NOT NULL THEN 'unknown:errored'
           WHEN json_extract(facts_json, '$.evidence') = 'missing' THEN 'unknown:missing'
           WHEN EXISTS (SELECT 1 FROM json_each(facts_json) WHERE key IN ('own_item_overflow', 'topic_overflow',
                        'after_close_overflow', 'retaught_overflow', 'verdicts_overflow', 'reveal_events_overflow'))
             THEN 'ids_overflowed'
           ELSE 'complete'
         END AS evidence
  FROM decision_records WHERE kind = 'check_end')
SELECT month, writer, COALESCE(json_extract(facts_json, '$.inputs_comparison'), 'unknown') AS inputs, evidence,
       COUNT(*) AS ends
FROM ends WHERE writer IN ('screen_at_serve', 'screen_at_close')
GROUP BY month, writer, inputs, evidence ORDER BY month, writer, inputs, evidence;
```

A generated check's ends per month (the end event's own month) and how many have no record (a failed write, or an end
before this landed):

```sql
SELECT substr(e.created_at, 1, 7) AS month, e.event, COUNT(*) AS ends, SUM(d.id IS NULL) AS without_record
FROM lesson_delayed_checks AS e
LEFT JOIN decision_records AS d
  ON d.kind = 'check_end' AND d.detail_table = 'lesson_delayed_checks' AND d.detail_id = e.id
WHERE (e.event = 'exposed' AND COALESCE(json_extract(e.detail_json, '$.at'), '') != 'answer')
   OR (e.event = 'missing'
       AND e.reason IN ('restates_lesson', 'same_as_lesson_check', 'answer_shown', 'screen_uncertain'))
GROUP BY month, e.event ORDER BY month, e.event;
```

`learnloop why item:<id>` lists a check's records by subject with no further work
(`test_why_item_shows_the_records_by_subject`).

## Tests

`tests/test_check_end_records.py` and `tests/test_check_end_screen_records.py` (new), with
`tests/check_end_records_helpers.py`; beside existing tests: `tests/test_provenance.py` (the writer declared, its
rebuild count), `tests/test_lesson_steps_ls6b_census.py` (the new census sites classified), and
`tests/lesson_replies_helpers.py` (Stage 1's seven reading fixtures moved there from `test_lesson_reply_priming.py`).
No pin, golden, snapshot or ratchet was written.

## What the review changed (one fix round)

1. **Recording could fail the end** (the screen read the clock outside the quiet wrapper; a savepoint does not isolate
   a transaction-aborting failure). Confirmed. The whole recording, argument building included, is inside one quiet
   wrapper at every writer; no writer reads the clock for the record (the decision's instant or the end event's
   `created_at`); the contract is narrowed to ordinary statement failures, in the module docstring and above; tests
   make the database refuse the insert for every writer.
2. **Attribution came from a later reread, and `agrees` hid a changed branch.** Confirmed. The deciding read hands back
   its own evidence (`topic_exposure(observed=...)`), the after-close read names the instant it used, nothing is read
   after the decision returns, and `agrees` is gone. Then, on the coordinator's decision, a writer ending a check
   outside a transaction has the same call read the later branches, so `decided_alone` can be recorded; the serving
   build does not (above).
3. **Screens could not tell the lesson from a changed vault.** Confirmed, and the non-monotone counterexample too. No
   first failing turn; a fingerprint of the non-transcript inputs on every screen's receipt (no migration) and a
   `same`/`different`/`unknown` comparison on the refusal's record.
4. **Retention removed the evidence and the queries read absence as agreement.** Confirmed. `check_end` payloads are
   exempt from pruning; every query carries the evidence class, months come from the decision's `at`, and a query
   counts ends without a record; no pending-record retry (completeness is not provable from the records alone).
5. **A certification record could take another task's rows as its cause; `tasks`/`retimed` truncated silently.**
   Confirmed (`scheduler.apply_eligibility_writes` passes the decision's rows to every withdrawal). Causes come from
   the task's own reason; the decision is context (`decision_*`) with overflow counts.
6. **"Lesson went on" was always a lesson reply.** Confirmed (`_moved_since_claim` compares the latest turn of any
   action). `journal_advanced` unless a displayed turn after the claim is established.
7. **Recording work was unbounded.** Confirmed. The record reuses the decision's rows; what it still reads is capped
   (above).
8. **Tests that would pass with the feature broken.** Confirmed. Added: a real failing insert for every writer, the
   paths that rebuild or replay over an eligible unended check, the same-reason race, mixed certification tasks,
   bookkeeping-only advancement (and a rejected teacher turn), retention, the screens' fingerprint comparison both
   ways, and the queries' unknowns.
