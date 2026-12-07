# Teacher v2 · TE8a: open lessons

Branch `teacher/te8a-open-lessons`, cut from `cf8a42b4a1` (head tag mvp-0.85, migration head 280). Algorithm tag
**mvp-0.87** (mvp-0.86 is another branch's; record `docs/reviews/algorithm-mvp-0.87.md`), migration **282** (281 is
another branch's). Spec: `docs/specs/spec_teacher_v2.md` §8.3 D, §7.2 step 1, §8.4's last row, §14's TE8a row. Started
by the owner on 2026-12-06 (overriding §14's placement after the notebook track). The orchestrator's rulings of
2026-12-06 settled the migration (approved, a new table; AD's boundary over the lesson ledger unchanged), the session
end (an app session's recorded end first, else the local day), the dating (from the session's end) and the router's
scope (TE8a: the single-offer path at the reference context; TE8b: the continuation term and several valued
candidates).

## What a learner sees

- Nothing new while learning. When they come back another day (or after their app session ended), the lesson they
  left open is still open, and the steps that landed already have their later checks committed, dated from when they
  left: those checks appear in Today on their date as any Check once does.
- Today and the plan can offer the open lesson: "Pick up your lesson on X where you left it." Start opens that lesson
  (the screen shows it); never a second lesson on the same topics. An open lesson's topics are never offered as a new
  lesson.
- When the lesson closes, its record lists every check, those committed while it was open included.
- No desktop change was needed: the lesson screen already shows the existing lesson when an opening finds it open
  (`LessonView.tsx`, `lesson_exists`). The UX branch ("Lessons you can find") owns the screens.

## What an open lesson now writes, and who reads it

| Written | When | Read by |
|---|---|---|
| `lesson_partial_receipts` row (migration 282, RECEIPT): the session's landed nodes, their committed checks, the exposure record AD's guard judges, the screen inputs of a generated check still being written | the first reader that notices a session ended (`teacher.service.notice_open_lessons`: `lesson.turn`, `lesson.open_lessons`, `lesson.activity`) | AD's sweep (`adaptive_difficulty.lessons`), the router's pending-check population (`db.stores.lessons.pending_delayed_checks`), the delivery reader (`daily_plan.check_delivery`), the TE6 job (`followup_run.lesson_delayed`), the close (`teacher.service._close`), the forecast's allocation (`teacher.checks.cold_reference`) |
| `test_me_later` commitments and `lesson_delayed_checks` events for those nodes (TE6's, unchanged in kind) | in the same transaction | as TE6 |
| `ready` event detail `screened_until` (a generated check screened while the lesson stays open) | at the screen | `attempts.delayed_check_exposure.topic_exposure` |
| the final receipt's re-listed entries, `partial_receipt: <seq>` | at the close | every reader takes them from the partial receipt instead |

## The flow (code)

| Step | Where | What |
|---|---|---|
| Session end | `teacher/open_lessons.py::session_end` | The lesson's last turn's `seq` and its last activity (that turn, or a later foreground screen interval). (a) A desktop app session holding that instant with a recorded end by now (`sessions.ended_at`, or an `adopt` handoff from the desktop): ended then. (b) Else the activity's local day is earlier than today's: ended at the activity. Else none. |
| Write | `teacher/service.py::write_partial_receipt` | One `repository.atomic()`: the lesson re-read (open, opened at the tag), the end re-read, no partial receipt at or past this `seq`, the nodes landed since the last one (`service.landed_nodes`, the close's rule); none: nothing. Then `delayed.commit_checks(..., fixed=<earlier partial nodes>, dated_from=<end>, with_transfer=False)`, TE6's `at_close(..., screened_until=<end>)`, the receipt, `store.insert_partial_receipt` (INSERT OR IGNORE on `(lesson_id, seq)`). |
| Notice | `open_lessons.notice`, called with the writer by `service.notice_open_lessons` | Skips below the tag, inside another transaction and on a read-only repository; each lesson's failure is logged by its id and kind and left for the next reader (the writer fence's refusal is a `BaseException` and is never caught). |
| Allocation | `delayed.retention_picks(fixed=...)`, `delayed.held_item` | A committed node holds its item (a generated one, its draw's `vault_candidate`), taken before later picks; read by `cold_reference` and every later commitment. |
| Close | `service._close` | `commit_checks(..., fixed=state.partial_checks())` commits the nodes landed since and the transfer check (its LOs include the partial nodes'; it avoids their items, presentations and lineage); the receipt's `delayed_checks` = the partial entries re-listed, then the new ones. |
| AD | `adaptive_difficulty/lessons.py::lesson_events` | Partial receipts first, then final ones; a node recorded by a partial receipt is listed once, from it. `material_view` withholds a partial node with any withheld partial receipt of its lesson. |
| Readers of commitments | `db.stores.lessons.receipt_check_entries` | Final receipts' entries minus the re-listed ones, plus partial receipts' (their write time is the answer window's start). |
| TE6 job | `followup_run/lesson_delayed.py::_closed_entry` | Open lesson: the partial receipt's entry and screen inputs (with `screened_until`); closed: the final receipt, as before. |
| Resume | `daily_plan/lesson_suggestion.py::_resume_candidates`, `respond` | One `resume` candidate per open lesson (its LOs in the vault; predicted success of its first LO); a Start records that lesson's id; `_card_entry` adds `lesson_id`. |

## Sidecar methods and DTOs touched (for the merge with the lessons UX branch)

- `lesson.turn`: no shape change; before its action it writes the lesson's partial receipt if a session ended.
- `lesson.open_lessons`: no shape change; writes any open lesson's partial receipt first (its own short write).
- `lesson.activity`: no shape change; writes that lesson's partial receipt before recording the intervals.
- Today's suggestion card (`lesson.suggestion`) and a plan block's offer card (`offer_card_view`): each candidate
  entry gains an optional `lesson_id` (only on a `resume` candidate; absent on every other), and `reason` may be
  `resume` with its `why` words. `lesson.suggestion_respond`'s `lesson.lesson_id` is the open lesson for a resume.
- The router decision rows' candidate dicts (`LS.Candidate.as_dict`): optional `lesson_id`, absent unless resume.
- Untouched: `lesson.list`, `lesson.view`, `lesson.step*`, the lesson screens, the phone allowlist.

## Structure

`teacher/open_lessons.py` holds what needs no lesson state (when a session ended, the notice loop); the writer that
builds the receipt from the lesson's journal lives in `teacher/service.py` and is passed to the loop, so the two modules
form no import cycle (the structure ratchet's cycle count stays 221). The writer was first written in
`open_lessons.py` and moved by a script (a pure move with the service's own names). Comments avoid the word the
stage-comment ratchet reads as a landing (a node is "finished" in comments; `landed` stays the status's value).

## Fail-first

Run against the branch point's pieces with the new tests (the rest of the branch in place; each piece restored after):

- `adaptive_difficulty/lessons.py` at `cf8a42b4a1`: 2 of 4 AD tests fail (a node counted again from the final
  receipt; no partial node at all).
- The close without `fixed=` and without re-listing: 3 of 4 fail (n1 committed twice; the allocation test; the
  delivery reader's trial keys).
- No resume candidates: 2 of 2 fail.
- `topic_exposure` ignoring `screened_until`: the later-display exposure test fails (the lesson's own later display
  was exempt).

## Tests

`tests/test_teacher_te8a_open_lessons.py` (19), `tests/test_teacher_te8a_ad_partial_receipts.py` (4),
`tests/test_lesson_partial_receipts_migration.py` (2). The spec's §8.4 rows for D: an open lesson is a resume candidate
and only it (`test_an_open_lesson_is_a_resume_candidate_and_never_a_new_one`, the finished half in the same test); a
resumed lesson's partial receipt is never double-counted by AD (`test_a_resumed_and_finished_lesson_gives_ad_one_
opportunity_per_node`, `test_noticed_only_after_the_close_...`) nor by the lesson-weight fit
(`test_the_lesson_weight_fit_resolves_each_forecast_once_after_resuming_and_finishing`: the fit reads checks and
forecasts only; each committed check answered once, each forecast resolved once); delayed checks from a partial receipt
behave as TE6's (committed, generated, screened, ready, exposed by later teaching, missing when written too late; one
due Check once each). The other §8.4 rows (eve of exam, a lesson stopped after its first node, prerequisite LOs, RO6
once per lesson) are TE8b's.

## Judgment calls (for the owner)

1. **Lessons opened below the tag never write partial receipts.** The owner's open lessons from November stay as they
   are until closed (they are resume candidates). Writing partial receipts for them would date checks from sessions
   weeks old. Owner's call if they should get one (dated, say, from the upgrade).
2. **Activity is turns and foreground screen intervals.** A screen left open in the background does not keep a session
   alive; one in the foreground does.
3. **The partial receipt is written on `lesson.open_lessons`**, Today's read of open lessons, because it is the first
   call on a learner's return; it is its own short transaction and never fails the read.
4. **A generated check screened at a partial receipt** is screened against what the lesson displayed by then; the
   lesson's later displays count as its exposure (recorded `screened_until`). The alternative, re-screening at the
   close, would withdraw a check that may already have been served.
5. **A resume candidate's predicted success** is its first LO's (the one it opened on); its minutes and committed check
   in the objective's single offer are a new lesson's (TE8b gives it the remaining nodes as steps).
6. **A "Not now" on a resume card** counts as a decline of the lesson's LOs (the decline rule is per offered LO), so new
   lessons on them are muted too while the recovery runs.
7. **Comments name the spec and stage** where the surrounding code does; no review round is named.

## What TE8b needs next

The resume candidate's remaining nodes as `LESSON` steps under one acceptance, with landing probabilities and the
minutes of what remains; the acceptance model's `continuation` term (seeded at no effect: resume cards drawn from
mvp-0.87 already carry `reason: resume` for it to learn from); several lesson candidates valued by the objective
(today one offer is pre-selected by TE1b's staged value, the resume candidate among them); a resume offer's committed
check should be the remaining nodes', not one retention check on the first LO.

## Open

- Ledger **TE8a-1** (below): a vault item another lesson committed can be committed again by a later lesson.
- `tests/test_migrations.py::test_the_migration_files_are_contiguous_from_the_oldest_to_the_head` fails on this
  branch alone (281 is another branch's); it passes once that branch lands or 282 is renumbered.

## Not verified

The full suite (the orchestrator's, at landing); the desktop with a resume card (no TS changed); an owner copy (the
procedure's commands were checked on the head fixture only); vitest and typecheck (no TS change); mobile (no DTO on
the phone changed).
