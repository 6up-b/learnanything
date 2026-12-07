# mvp-0.87: open lessons (teacher v2 TE8a)

The successor of mvp-0.86 (reveal adjudication) for teacher v2 TE8a (spec `docs/specs/spec_teacher_v2.md` §8.3 D,
§7.2 step 1, §8.4's last row; record `docs/reviews/teacher-te8a.md`): one constant (`OPEN_LESSONS_ALGORITHM_VERSION`
in `algorithm_versions.py`, read through `open_lessons_on`) last in `SUCCESSOR_CHAIN`, one upgrade row
(`ops/upgrades.py`: `idempotent_projection`) and one test row (`tests/test_upgrades.py`). Migration 282
(`282_lesson_partial_receipts.sql`, two tables), after 281's. Built on mvp-0.85 while mvp-0.86 was another branch's
and merged onto it at `034fb46dc7`.

**One tag, not two.** The spec names a teacher successor (AD reads partial receipts) and a router successor (the
candidate set changes). They are one change point: a resume candidate is the router's half of the same fact a partial
receipt records (a lesson left open), neither is useful without the other, and they share every reader's gate. One
constant keeps one upgrade row and one place to renumber; two tags would add an intermediate state (receipts with no
resume, or resume with no receipts) no vault should hold.

## What changes at the tag

- **A lesson opened at the tag and left open writes a partial receipt at a desktop boundary, and only there**
  (`lesson_partial_receipts`, `teacher.open_lessons`). Four boundaries, each one of the desktop's own operations:
  `end_session`, `start_session`, the desktop opening the vault, and the desktop's first `get_daily_plan` of a local day
  (once per process and day). At each, every open lesson opened at the tag that landed a node no partial receipt
  recorded yet gets one: no inference of which sitting ended. Never a remote read, never a phone's request, never
  `lesson.turn`. A receipt written while the learner is still in the lesson is harmless: a later receipt and the close
  commit only the nodes landed since, and a check's exposure is judged by its answer when it is served. The receipts run
  after the operation's response is built, in their own failure boundary (`learnloop_sidecar.lesson_boundaries`): an
  ordinary failure is logged and left for the next boundary; the writer fence's refusal stops the maintenance at once
  and the completed response stands. Authority is checked at the writer (`open_lessons.may_write`): the desktop's
  origin only, at the tag, on a writable repository, outside every other transaction. Each write is its own short
  transaction; `seq` is the lesson's last turn (UNIQUE with the lesson), `session_ended_at` its last activity (its last
  turn, or the lesson screen's last foreground interval when that ended later).
- **Its landed nodes' delayed retention checks are committed then** (`teacher.delayed.commit_checks` with TE6's draw
  and `delayed_generated.at_close`), **dated from the lesson's last activity** (`dated_from`), retention only: the
  lesson's one transfer check stays its close's. Nothing is screened at a boundary.
- **One principle protects a check from its commitment to its answer.** Before publication the turn comparison
  protects a generated check; from publication on (its item exists) the display-time reveal accounting protects it,
  as it protects any of the lesson's items. There is no third state.
- **A generated check a partial receipt committed is screened when it is served** (`teacher.delayed_generated`'s TE8a
  paragraph). Its job writes the question and does not screen it, even after the lesson closed. While it waits it is
  neither `missing` nor served, however late (`scheduling.lesson_delayed.waits_for_serve_screen`). On or after its date
  the serving build (`scheduling.lesson_delayed_serve.publish_due`) asks the check's job to screen it (one pending run
  per check: `followup_serve.queue.screen_lesson_delayed_again` re-queues only a finished job). The job
  (`followup_run.lesson_delayed`) screens it in one write transaction against the lesson's journal as it stands
  (`teacher.displays.screen_exposure`: TE6's screen inputs, everything the lesson displayed to its latest turn) and
  records the screen with that turn (`lesson_delayed_screens`, migration 282: one row per check and turn, its verdict
  and receipt). A first pass makes the check `ready` (its commitment); a failure records `exposed` with the gate (the
  delivery reader's `generated_exposed`). The job never claims or publishes. The serving build is the only publisher:
  it claims a ready check only while the lesson's latest turn in `lesson_turns` is the turn of its latest passing
  screen, recording that turn on `served`; otherwise it serves nothing of it and asks the job again, whose next screen
  is recorded the same way. A claimed check whose file is not written yet (a failure between the claim and the file)
  is published only while the lesson's turn has not moved; after a move it is recorded `exposed`
  (`lesson_went_on_before_publication`) and never published. No receipt or boundary is needed: the journal alone
  decides, so a re-screen always finishes (phone-only use included), and a closed lesson's turn no longer moves.
- **Everything the lesson displays is screened**: from the tag, a lesson's displayed texts include the grader's
  feedback on its checks and probes (`teacher.displays.displayed_texts`), and its screen counts every probe it ever
  served (answered or retired since) among its own checks and the question that probe displayed among its texts
  (`teacher.displays.screen_inputs`: a probe's premise can state another question's answer). A served probe item that
  cannot be read back fails the screen closed (gate `displayed_content_unrecoverable`: `exposed` at serve, TE6's
  `missing` at a close's screen). All of this is gated on the lesson row's tag, so a lesson opened below it is screened
  as before.
- **Every display after a commitment is accounted.** From the tag, a check's and a probe's grader feedback, and a
  probe's question when it is first served, go through the display accounting the lesson's teacher turns use
  (`teacher.service._record_reveals`, passed as `_display_account`), in the transaction that journals the result or
  the `probe_served` entry, with its frozen identities kept on that record (`exposure_identities`, read back by the
  receipt's exposure, never recomputed; a served question keeps its own item's identity beside them, is no reveal
  on its own item, and links its reveals to the probe's attempt, so the probe's own answer is not made dependent by
  its own question, `excluding_attempt_id`): an item-specific reveal on every item of the lesson's topics whose answer it
  overlaps, the lesson's committed vault items and its published, unanswered generated checks included. So a later
  answer to a vault check whose answer the feedback gave, or to a published generated check, is not cold (the reveal
  ledger's own rule, `serve_eligibility.check_once_at_attempt`; for a generated check `attempts.delayed_check_exposure`
  reads an item-specific reveal from its own lesson too).
- **Exposure is about the check's own question and answer, never its topic** (`attempts.delayed_check_exposure` is
  TE6's): the lesson's other inline checks on the topic leave a check standing, and the committing lesson's own
  displays are left out of the topic-level read only; the close records the fact on each re-listed entry
  (`taught_again_after_commitment`), deciding nothing. A vault item's check committed by a partial receipt is not
  screened again: the reservation keeps its item out of every lesson's picks and checks, and every display that gives
  its answer away is a reveal on it.
- **Never twice.** A node a partial receipt committed keeps its allocation: its vault item (or, for a generated check,
  its draw's vault candidate) is excluded from every new pick from the start (`retention_picks(fixed=...)`, read by the
  forecast's `cold_reference` and by the next commitment alike), whatever the nodes' order. **And across lessons**
  (ledger TE8a-1): every item an unanswered lesson check is committed on, from any lesson, is reserved by id
  (`delayed_checks.reserved_items`) in the allocation, `cold_reference`, availability (`check_available`: the lesson
  brief's words and the offer's seed) and the offer's dry minutes, so two lessons never commit one pending item and one
  answer never settles two checks. The close commits only the nodes landed since and re-lists the partial receipts'
  entries marked `partial_receipt: <seq>` (`db.stores.lessons.FROM_PARTIAL`). Readers of committed checks take each
  from its partial receipt once (`receipt_check_entries`).
- **A reserved-only offer prices no check.** The offer's check record says when a generated question would be used and
  is not priced (`generated: {would_generate, priced: false}`); such a check is left out of the rollout's typed checks
  (`lesson_offer.typed_checks`), so the offer prices no check at all, while the record keeps its delivery statistics.
- **The lesson's own published check does not end it**: its hold leaves the lesson's protection digests
  (`brief.protection_state(own_lesson_id=...)`); it stays withheld everywhere (no help on it, its answer never shown).
- **AD reads partial receipts** (`adaptive_difficulty.lessons.lesson_events`): the table is READING under the same
  material-view rules as `lesson_receipts`; the firewall admits `("lesson", "landed", "lesson_partial_receipts")`. One
  opportunity per lesson node and LO, from the first receipt naming it (its write time is the source time); a node a
  partial receipt recorded is not listed again from a later partial or the final receipt. The lesson-weight fit reads
  checks and forecasts, never receipts, so nothing it reads changes.
- **Resume candidates** (`daily_plan.lesson_suggestion.build_candidates`): one `resume` candidate per open lesson
  (`ref` `resume:<lesson id>`, its LOs, `lesson_id`), scored by TE1b's acceptance model at the reference context (no
  term of its own), on Today's card and in the objective's single offer; the open lesson's LOs stay out of the new
  candidates. A resume card's Start records the open lesson's id as the response's lesson, so the opening the screen
  sends finds it open (`lesson_exists`) and the screen shows it: no second lesson. A Start whose lesson closed since
  the card was drawn is taken back in its transaction (an `expired` row, reason `resume_lesson_closed`; nothing
  resumed). Words: "Pick up your lesson on X where you left it."

Below the tag every answer and every stored byte is mvp-0.86's: no partial receipt or screen at serve is written (the
writers are gated and both tables' inserts are fenced), a check's or probe's result carries no `exposure_identities`
and its feedback writes no reveal, a served probe's question freezes only its own item's identity and writes no reveal, a lesson's screen inputs are TE6's, a final receipt carries no `partial_receipt` entry, every reader above meets no
partial row, no item is reserved across lessons (the candidate rule as before), a written generated question whose job
runs after its date is `missing` (the job's date test, as TE6 built it), the offer prices its check as before, and an
open lesson's LOs are only left out of the candidates.

**A lesson opened below the tag keeps its predecessor's record** after the upgrade (`open_lessons.lesson_on` reads the
lesson row's own tag): a partial receipt for a lesson open since before the upgrade would commit checks dated from
activity weeks earlier. It is still a resume candidate (the candidate reads only the lessons table).

## A boundary days after the lesson was left

Checks are dated from the lesson's last activity, not from the boundary, so a boundary days later (the desktop opened
again on day 8) dates them in the past. What TE6's commitment code does with that date: a vault check's Check once is
simply due (the intent resolver serves one item per due check; the same as any check whose date passed while the
learner was away, and never more than one check per landed node); a generated check whose question could not be
written by its date is `missing` with TE6's reason `not_written_by_its_date` (the job's own date test refuses it before
any model call), never written late. Tests: `test_a_vault_check_receipted_days_later_is_one_due_check`,
`test_a_boundary_days_later_dates_its_checks_in_the_past_and_they_behave_as_te6s`.

## The upgrade

`Link(mvp-0.87, idempotent_projection)`: only lessons opened after the upgrade write partial receipts, and only at
boundaries after it; the resume candidate reads the lessons table as it is. No stored receipt, check, forecast,
commitment or opportunity is reinterpreted, and the rebuild reproduces the same derived rows (AD's opportunities are
receipts; its replay reads them as recorded). Migration 282 adds two empty tables; it is applied by the vault's normal
migration step before the activation.

## Both sides, tested

- `tests/test_teacher_te8a_open_lessons.py::test_below_the_tag_an_open_lesson_writes_nothing_and_is_only_left_out`: at
  mvp-0.86 a lesson left open across a day writes no partial receipt and no commitment until it closes, no candidate
  carries `lesson_id` or the `resume` reason, and the close's receipt has no re-listed entry.
- `::test_a_lesson_opened_below_the_tag_keeps_its_predecessors_record_after_the_upgrade`.
- `::test_the_receipt_at_the_tag_without_a_boundary_is_the_predecessors_shape`: at the tag, a lesson closed with no
  boundary while it was open writes the receipt the predecessor wrote.
- `tests/test_teacher_te8a_serve_screen.py::test_below_the_tag_a_written_question_whose_job_runs_after_its_date_is_missing`
  (mvp-0.86, the predecessor, and mvp-0.84).
- `tests/test_teacher_te8a_boundaries.py::test_below_the_tag_availability_reads_as_before`, and the reserved-only
  offer's below-tag half in `::test_a_reserved_only_offer_prices_no_check_and_keeps_its_delivery_statistics`.
- `tests/test_teacher_te8a_ad_partial_receipts.py::test_without_partial_receipts_the_reading_is_te3as`, and
  `::test_replay_of_the_recorded_partial_receipts_equals_the_live_and_rebuilt_state`.
- `tests/test_upgrades.py` runs the row (activation, recovery after a death at each point, an idempotent re-run).

## Identities

The nine identity pins whose input carries the init config's tag moved with it, as with every tag
(`A1-A4.manifest_hash.init`, `C3.boundary.init`, `C3.boundary_offer.init`, `C3b.chooser`, `C3b.chooser_offer`,
`C3b.start_key`, `C3b.start_key_offer`, `C5.init`, `C6.init`); regenerated with `tests/test_identity_pins.py --write`.
No other pin moved. `tests/goldens/effective_defaults.toml` shows the new `algorithm_version` line;
`tests/cli_surface.json` the new `upgrade --to` default (that line only); `tests/fixtures/diagnosis_journey_golden.json`
the tag on its recorded rows (regenerated with `DIAGNOSIS_JOURNEY_WRITE_GOLDEN=1`; every changed line is the tag
alone); `tests/goldens/placement_stored_misses.json` the tag in the placement report's manifest (regenerated with
`LEARNLOOP_WRITE_GOLDEN=1`; the tag is its only difference). `tests/test_ep2_route_requests.py`'s `objective_block` and `objective_interrupt` digests were
re-pinned by hand (that test has no writer): the routes' normalized payloads, dumped from that test on main `a60fd8ead7`
and on the merge, are equal once the stored cards' `decision.algorithm_version` (once and twice) reads mvp-0.86. `tests/goldens/grade_application/history.json` moved
by eleven lines of hashes only (three diagnosis input capture records' ids and their four grading/text/transport capture
rows, a paid regrade's cache key): their inputs hold the head tag raw, while the record shows it as `<head tag>`.
Regenerated with `GRADE_APPLICATION_GOLDEN_WRITE=1`; on a `git archive` export of main `a60fd8ead7` with only its head
tag's constant renamed to mvp-0.87, the test's `GRADE_APPLICATION_GOLDEN_ACTUAL` output is byte-identical to this
branch's.

## Owner-copy procedure (counts only, read-only)

Not run on an owner copy here. On a backup-API copy under `fixtures-local/` (`learnloop.db.copies.copy_tree_with_databases`,
through the isolation wrapper), upgraded to mvp-0.87 (`learnloop upgrade --vault <copy> --to mvp-0.87`), print counts
only, never a row's content:

```
SELECT algorithm_version = 'mvp-0.87' AS opened_at_tag, closed_at IS NULL AS open, COUNT(*) FROM lessons
  GROUP BY 1, 2;                                    -- expect no open lesson opened at the tag right after the upgrade
SELECT COUNT(*) FROM lesson_partial_receipts;       -- expect 0 at the upgrade
SELECT COUNT(*) FROM lesson_delayed_screens;        -- expect 0 at the upgrade
SELECT COUNT(*) FROM ad_reading_opportunities WHERE source_table = 'lesson_partial_receipts';   -- expect 0
SELECT decision_kind, COUNT(*) FROM router_decisions WHERE decision_kind IN ('lesson_suggestion', 'plan_block')
  AND (candidates_json LIKE '%"reason": "resume"%' OR detail_json LIKE '%"reason": "resume"%')
  GROUP BY decision_kind;                           -- decisions that drew a resume candidate since the upgrade
```

The statements were run read-only (`mode=ro`) against a backup-API copy of the head fixture
(`fixtures/migration_head`, migration 282; script kept outside the checkout): each parses and returns its counts
(none, 0, 0, 0, none on that fixture). Rename `'mvp-0.87'` if the tag is renumbered at landing.
