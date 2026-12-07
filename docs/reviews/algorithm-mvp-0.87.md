# mvp-0.87: open lessons (teacher v2 TE8a)

The successor of mvp-0.85 for teacher v2 TE8a (spec `docs/specs/spec_teacher_v2.md` §8.3 D, §7.2 step 1, §8.4's last
row; record `docs/reviews/teacher-te8a.md`). Built while another branch holds mvp-0.86, so it is renumbered at landing
if that branch lands first: one constant (`OPEN_LESSONS_ALGORITHM_VERSION` in `algorithm_versions.py`, read through
`open_lessons_on`) last in `SUCCESSOR_CHAIN`, one upgrade row (`ops/upgrades.py`: `idempotent_projection`) and one test
row (`tests/test_upgrades.py`). Migration 282 (`282_lesson_partial_receipts.sql`; 281 is another branch's).

**One tag, not two.** The spec names a teacher successor (AD reads partial receipts) and a router successor (the
candidate set changes). They are one change point: a resume candidate is the router's half of the same fact a partial
receipt records (a lesson left open), neither is useful without the other, and they share every reader's gate. One
constant keeps one upgrade row and one place to renumber; two tags would add an intermediate state (receipts with no
resume, or resume with no receipts) no vault should hold.

## What changes at the tag

- **A lesson opened at the tag and left open writes a partial receipt when its session ends**
  (`lesson_partial_receipts`, `teacher.open_lessons`). A session ends at its app session's recorded end (`sessions.ended_at`,
  or an adoption away from the desktop in `session_handoffs`) when the lesson's last journalled activity (its last
  turn, or the lesson screen's last foreground interval) falls inside that app session; otherwise when that activity
  falls on an earlier local day than now. No constant: both are facts the journal already records. The first reader
  that notices writes it (`lesson.turn` before its action, `lesson.open_lessons` at Today's open, `lesson.activity`
  before the screen's first interval of a new session), in its own short transaction, never inside another
  transaction or on a read-only repository, and a failed write is logged and retried by the next reader. `seq` is the
  lesson's last turn at the end (UNIQUE with the lesson), so two readers write one row. A session that landed nothing
  since the last partial receipt writes none.
- **Its landed nodes' delayed retention checks are committed then** (`teacher.delayed.commit_checks` with TE6's draw
  and `delayed_generated.at_close`), **dated from the session's end** (`dated_from`), retention only: the lesson's one
  transfer check stays its close's. A generated question admitted already is screened against what the lesson
  displayed by the session's end, and the `ready` event records `screened_until`; from then the lesson's own later
  displays count as exposure of that check (`attempts.delayed_check_exposure.topic_exposure`). A question written
  later is screened from the partial receipt's own screen inputs while the lesson is open, and from the final
  receipt's (the whole lesson) once it has closed.
- **Never twice.** A node a partial receipt committed keeps its allocation: its vault item (or, for a generated check,
  its draw's vault candidate) is taken before any later node's pick (`retention_picks(fixed=...)`, read by the forecast's
  `cold_reference` and by the next commitment alike), so an answer to it since never moves a later node's item, and it
  is never committed again. The close commits only the nodes landed since and re-lists the partial receipts' entries
  marked `partial_receipt: <seq>` (`db.stores.lessons.FROM_PARTIAL`). Readers of committed checks take each from its
  partial receipt once: `pending_delayed_checks` (the router's population) and the delivery reader
  (`daily_plan.check_delivery.classify`) read `receipt_check_entries`.
- **AD reads partial receipts** (`adaptive_difficulty.lessons.lesson_events`): the table is READING under the same
  material-view rules as `lesson_receipts`; the firewall admits `("lesson", "landed", "lesson_partial_receipts")`. One
  opportunity per lesson node and LO, from the first receipt naming it (its write time is the source time); a node a
  partial receipt recorded is not listed again from a later partial or the final receipt. The lesson-weight fit reads
  checks and forecasts, never receipts, so nothing it reads changes.
- **Resume candidates** (`daily_plan.lesson_suggestion.build_candidates`): one `resume` candidate per open lesson
  (`ref` `resume:<lesson id>`, its LOs, `lesson_id`), scored by TE1b's acceptance model at the reference context (no
  term of its own), on Today's card and in the objective's single offer; the open lesson's LOs stay out of the new
  candidates. A resume card's Start records the open lesson's id as the response's lesson, so the opening the screen
  sends finds it open (`lesson_exists`) and the screen shows it: no second lesson. Words: "Pick up your lesson on X
  where you left it."

Below the tag every answer and every stored byte is mvp-0.85's: no partial receipt is written (the writer is gated and
the table's inserts are fenced), a final receipt carries no `partial_receipt` entry, every reader above meets no
partial row, and an open lesson's LOs are only left out of the candidates.

**A lesson opened below the tag keeps its predecessor's record** after the upgrade (`open_lessons.lesson_on` reads the
lesson row's own tag): a partial receipt for a lesson open since before the upgrade would commit checks dated from a
session that ended weeks earlier. It is still a resume candidate (the candidate reads only the lessons table).

## A late-noticed session

A session is dated from its end, not from when it is noticed, so a session noticed days later dates its checks in the
past. What TE6's commitment code does with that date: a vault check's Check once is simply due (the intent resolver
serves one item per due check; the same as any check whose date passed while the learner was away, and never more than
one check per landed node); a generated check whose question could not be written by its date is `missing` with
TE6's reason `not_written_by_its_date` (the job's own date test refuses it before any model call), never written late.
Tests: `test_a_late_noticed_vault_check_is_one_due_check`,
`test_a_late_noticed_session_dates_its_checks_in_the_past_and_they_behave_as_te6s`.

## The upgrade

`Link(mvp-0.87, idempotent_projection)`: only lessons opened after the upgrade write partial receipts, and only sessions
that end after it; the resume candidate reads the lessons table as it is. No stored receipt, check, forecast,
commitment or opportunity is reinterpreted, and the rebuild reproduces the same derived rows (AD's opportunities are
receipts; its replay reads them as recorded). Migration 282 adds one empty table; it is applied by the vault's normal
migration step before the activation.

## Both sides, tested

- `tests/test_teacher_te8a_open_lessons.py::test_below_the_tag_an_open_lesson_writes_nothing_and_is_only_left_out`: at
  mvp-0.85 a lesson left open across a day writes no partial receipt and no commitment until it closes, no candidate
  carries `lesson_id` or the `resume` reason, and the close's receipt has no re-listed entry.
- `::test_a_lesson_opened_below_the_tag_keeps_its_predecessors_record_after_the_upgrade`.
- `::test_the_receipt_at_the_tag_without_a_session_end_is_the_predecessors_shape`: at the tag, a lesson finished in one
  sitting writes the receipt the predecessor wrote.
- `tests/test_teacher_te8a_ad_partial_receipts.py::test_without_partial_receipts_the_reading_is_te3as`, and
  `::test_replay_of_the_recorded_partial_receipts_equals_the_live_and_rebuilt_state`.
- `tests/test_upgrades.py` runs the row (activation, recovery after a death at each point, an idempotent re-run).

## Identities

The nine identity pins whose input carries the init config's tag moved with it, as with every tag
(`A1-A4.manifest_hash.init`, `C3.boundary.init`, `C3.boundary_offer.init`, `C3b.chooser`, `C3b.chooser_offer`,
`C3b.start_key`, `C3b.start_key_offer`, `C5.init`, `C6.init`); regenerated with `tests/test_identity_pins.py --write`.
No other pin moved. `tests/goldens/effective_defaults.toml` shows the new `algorithm_version` line;
`tests/cli_surface.json` the new `upgrade --to` default (that line only).

## Owner-copy procedure (counts only, read-only)

Not run on an owner copy here. On a backup-API copy under `fixtures-local/` (`learnloop.db.copies.copy_tree_with_databases`,
through the isolation wrapper), upgraded to mvp-0.87 (`learnloop upgrade --vault <copy> --to mvp-0.87`), print counts
only, never a row's content:

```
SELECT algorithm_version = 'mvp-0.87' AS opened_at_tag, closed_at IS NULL AS open, COUNT(*) FROM lessons
  GROUP BY 1, 2;                                    -- expect no open lesson opened at the tag right after the upgrade
SELECT COUNT(*) FROM lesson_partial_receipts;       -- expect 0 at the upgrade
SELECT COUNT(*) FROM ad_reading_opportunities WHERE source_table = 'lesson_partial_receipts';   -- expect 0
SELECT decision_kind, COUNT(*) FROM router_decisions WHERE decision_kind IN ('lesson_suggestion', 'plan_block')
  AND (candidates_json LIKE '%"reason": "resume"%' OR detail_json LIKE '%"reason": "resume"%')
  GROUP BY decision_kind;                           -- decisions that drew a resume candidate since the upgrade
```

The four statements were run read-only (`mode=ro`) against a backup-API copy of the head fixture
(`fixtures/migration_head`, migration 282; script kept outside the checkout): each parses and returns its counts
(none, 0, 0, none on that fixture). Rename `'mvp-0.87'` if the tag is renumbered at landing.
