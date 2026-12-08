# Teacher v2 · TE8a: open lessons

Branch `teacher/te8a-open-lessons`, cut from `cf8a42b4a1` (head tag mvp-0.85, migration head 280) and merged with main
at `034fb46dc7` (reveal adjudication: mvp-0.86, migration 281). Algorithm tag **mvp-0.87** (record
`docs/reviews/algorithm-mvp-0.87.md`), migration **282**. Spec: `docs/specs/spec_teacher_v2.md` §8.3 D, §7.2 step 1, §8.4's last row, §14's TE8a row. Started
by the owner on 2026-12-06 (overriding §14's placement after the notebook track). The orchestrator's rulings settled the
migration (a new table; AD's boundary over the lesson ledger unchanged), the tag (one constant), the dating (from the
lesson's last activity), the router's scope (TE8a: the single-offer path at the reference context; TE8b: the
continuation term and several valued candidates), the boundaries (receipts only, at four desktop operations, no sitting
inference) and the screen of a partial receipt's generated check (when it is served, owned by its job).

## What a learner sees

- Nothing new while learning, past midnight included. When their practice session starts or ends, when the app opens
  again, or on the desktop's first plan of a new day, the lesson they left open is still open, and the steps that
  landed already have their later checks committed, dated from their last activity in the lesson: those checks appear
  in Today on their date as any Check once does. A generated check is looked at again on its date against everything
  the lesson showed by then; one the lesson gave away is withdrawn rather than asked cold.
- Today and the plan can offer the open lesson: "Pick up your lesson on X where you left it." Start opens that lesson
  (the screen shows it); never a second lesson on the same topics. An open lesson's topics are never offered as a new
  lesson.
- When the lesson closes, its record lists every check, those committed while it was open included.
- No desktop change was needed: the lesson screen already shows the existing lesson when an opening finds it open
  (`LessonView.tsx`, `lesson_exists`). The UX branch ("Lessons you can find") owns the screens.

## What an open lesson now writes, and who reads it

| Written | When | Read by |
|---|---|---|
| `lesson_partial_receipts` row (migration 282, RECEIPT): the nodes landed since the lesson's last partial receipt, their committed checks, the exposure record AD's guard judges, the boundary and the lesson's last activity | a desktop boundary, after its operation's response is built: `end_session`, `start_session`, the vault's opening, the desktop's first `get_daily_plan` of a local day (`learnloop_sidecar.lesson_boundaries.at_boundary`, `teacher.service.partial_receipts_at`) | AD's sweep (`adaptive_difficulty.lessons`), the router's pending-check population (`db.stores.lessons.pending_delayed_checks`), the delivery reader (`daily_plan.check_delivery`), the serving build and the TE6 job (`partial_retention_dues`, `delayed_generated.partial_commitment`), the close (`teacher.service._close`), the forecast's allocation (`teacher.checks.cold_reference`) |
| `test_me_later` commitments and `lesson_delayed_checks` events for those nodes (TE6's kinds) | in the same transaction (a generated check's `ready` and commitment only at its screen) | as TE6 |
| `lesson_delayed_screens` row (migration 282, RECEIPT): one screen at serve of a partial receipt's generated check, the lesson turn it read, its verdict and receipt | at each screen when served (the job, in its write transaction) | the serving build (`scheduling.lesson_delayed_serve._publish`, the latest passing screen's turn) |
| `screened_at_turn` on `served` | at the serving build's claim | the serving build's file step and its repair of a claimed check |
| `exposure_identities` on a `check_result` or `probe_result` (and reveal rows, basis `lesson:<id>`) | when the result is journalled, in its transaction (from the tag) | the reveal ledger's readers (`serve_eligibility.check_once_at_attempt`, `attempts.delayed_check_exposure`), the receipt's exposure (`service._receipt_identities`) |
| the final receipt's re-listed entries, `partial_receipt: <seq>` | at the close | every reader takes them from the partial receipt instead |

## The flow (code)

| Step | Where | What |
|---|---|---|
| Boundary | `learnloop_sidecar/lesson_boundaries.py::at_boundary`, called by `handlers/sessions.py` (both session operations), `context.py::load` (end of the open's maintenance) and `handlers/daily_plan.py::_lessons_on_new_day` | The desktop's own request on its primary context only; after the response is built; an ordinary failure logged by kind; the writer fence's refusal stops it and the response stands (the next request reloads the vault, the fence having counted the refusal). |
| Each lesson | `teacher/open_lessons.py::write_at_boundary` | Refuses without `may_write` (desktop origin, the tag, a writable repository, outside every transaction); every open lesson opened at the tag, each through the writer; an ordinary failure logged by the lesson's id and kind; the fence's refusal ends the loop. |
| Write | `teacher/service.py::write_partial_receipt` | One `repository.atomic()`: the lesson re-read (open, opened at the tag), its last turn and last activity (`open_lessons.last_activity`), the nodes landed that no partial receipt recorded (`service.landed_nodes`, the close's rule); none: nothing. Then `delayed.commit_checks(..., fixed=<earlier partial checks>, dated_from=<last activity>, with_transfer=False)`, TE6's `at_close(..., exposure=None)` (commitments and events, no screen), the receipt, `store.insert_partial_receipt` (INSERT OR IGNORE on `(lesson_id, seq)`). |
| Generated check, written | `followup_run/lesson_delayed.py::run` | A check `partial_commitment` names is written and not screened (read again in the seal's transaction, so a receipt written while the author worked counts). Its date's refusal is TE6's for a question not yet written. |
| Generated check, due | `scheduling/lesson_delayed_serve.py::publish_due`, `_publish` | A written, unscreened check on or after its date: `_screen_again` (its job re-queued only when finished). A ready one: `_publish`, the only publisher, claims it only while the lesson's latest turn is its latest passing screen's (`latest_passing_screen`), else `_screen_again`; its file step and the repair of a claimed, unwritten check require the claim's turn still to be the latest (else `exposed`, `lesson_went_on_before_publication`). |
| Generated check, screened | `followup_run/lesson_delayed.py::_screen_at_serve` → `delayed_generated.screen_at_serve` | On or after its date, one write transaction: `displays.screen_exposure` (TE6's inputs over the journal as it stands, every served probe's question included, and its latest turn), `screen`, the screen recorded with that turn; a first pass `ready` (commitment); a failure `exposed` with the gate. Nothing claimed or published. |
| Feedback, probe questions | `service._answer_check`, `probes.record_answer`, `probes.serve` (`account=service._display_account`) | From the tag, the grader's feedback shown with a result, and a probe's question when first served, go through `_record_reveals` in the transaction that journals the result or the `probe_served` entry (the probe's own item excluded; the question's reveals linked to the probe's attempt, which its answer's independence leaves out); the identities are kept on that record. |
| Allocation | `delayed.retention_picks(fixed=...)`, `delayed.held_item`, `delayed_checks.reserved_items` | A committed node holds its item (a generated one, its draw's `vault_candidate`), taken before later picks; every unanswered lesson check's item is reserved across lessons in the allocation, `cold_reference`, availability and the dry minutes. |
| Close | `service._close` | `commit_checks(..., fixed=state.partial_checks())` commits the nodes landed since and the transfer check; the receipt's `delayed_checks` = the partial entries re-listed (with `taught_again_after_commitment`), then the new ones. The close screens none of the partial receipts' checks. |
| AD | `adaptive_difficulty/lessons.py::lesson_events` | Partial receipts first, then final ones; a node recorded by a partial receipt is listed once, from it. `material_view` withholds a partial node with any withheld partial receipt of its lesson. |
| Readers of commitments | `db.stores.lessons.receipt_check_entries` | Final receipts' entries minus the re-listed ones, plus partial receipts' (their write time is the answer window's start). |
| Offer | `daily_plan/check_inputs.py::_generated_pricing`, `lesson_offer.typed_checks` | A check that would be generated (no vault item can be allocated) is not priced: the offer prices no check; its delivery statistics stay on the record. |
| Resume | `daily_plan/lesson_suggestion.py::_resume_candidates`, `respond` | One `resume` candidate per open lesson (its LOs in the vault; predicted success of its first LO); a Start records that lesson's id; a Start whose lesson closed is taken back; `_card_entry` adds `lesson_id`. |

## Sidecar methods and DTOs touched (for the merge with the lessons UX branch)

- `lesson.turn`: no shape change; writes no partial receipt and screens nothing.
- `lesson.open_lessons`, `lesson.activity`: unchanged from the branch point (observational).
- `start_session`, `end_session`: no shape change; each is a desktop boundary after its response is built (desktop
  origin only; never fails the session's operation).
- `get_daily_plan`: no shape change; the desktop's first build of a local day is a boundary after the plan is built.
- The desktop context's vault open (`SidecarContext.load` maintenance): a boundary at its end (never fails the open).
  `SidecarContext` gains one in-memory field (`lessons_reconciled_on`).
- A lesson offer's committed-check record (`lesson_offer` annotations, at the tag): gains `generated`.
- A resume card's Start whose lesson closed since: refused `not_found` (the card taken back).
- Today's suggestion card (`lesson.suggestion`) and a plan block's offer card (`offer_card_view`): each candidate
  entry gains an optional `lesson_id` (only on a `resume` candidate; absent on every other), and `reason` may be
  `resume` with its `why` words. `lesson.suggestion_respond`'s `lesson.lesson_id` is the open lesson for a resume.
- The router decision rows' candidate dicts (`LS.Candidate.as_dict`): optional `lesson_id`, absent unless resume.
- Untouched: `lesson.list`, `lesson.view`, `lesson.step*`, the lesson screens, the phone allowlist.

## Structure

`teacher/open_lessons.py` holds what needs no lesson state (the authority check, the last activity, the boundary loop);
the writer that builds the receipt from the lesson's journal lives in `teacher/service.py` and is passed to the loop, so
the two modules form no import cycle. A lesson's displays are read in one place, `teacher/displays.py` (the turn's
learner-facing texts, the displayed texts, the cited passages, TE6's screen inputs, the source book and the lesson's own
check items); the lesson service reads its state through it. The screen at serve is owned by the job's package:
`followup_run` reads the journal through `teacher.displays.screen_exposure`, never through `teacher.service`, whose
note door a generation job must not reach (`tests/test_notes_never_read.py`), while `scheduling` may not import
`teacher` at all (an edge from `scheduling.lesson_delayed_serve` to `teacher.delayed_generated` breaks 5 contracts, to
`teacher.service` 11, among them `frozen-cross-package-cycles`). So the serving build compares turn numbers (a read of
`lesson_turns`) with its latest passing screen's (`lesson_delayed_screens`) and asks the job; it never screens, and the
job never publishes. The sealed store keeps its three readers. The `lesson_delayed_checks` ledger (migration 279) holds
one event of each kind per check and a fixed list of kinds, so the screens at serve are a table of their own in
migration 282 (one row per check and turn). The probe answer path reaches the lesson service's display accounting by
an `account` argument (`teacher.probes` is imported by the service, never the reverse). Comments avoid the word the
stage-comment ratchet reads as a landing (a node is "finished" in comments; `landed` stays the status's value).

## Fail-first

Each piece reverted in the source alone, the named tests run, the file restored from git (scripts kept outside the
checkout):

| Piece | Test | Reverted |
|---|---|---|
| Grader feedback among the displays | `test_teacher_te8a_serve_screen.py::test_feedback_on_an_inline_check_that_states_the_answer_exposes_the_delayed_check` | 1 failed |
| The serving build's turn comparison | `::test_a_display_after_its_screen_sends_it_back_and_a_given_away_check_is_exposed_never_served` | 1 failed |
| A second passing screen recorded and read (publication compares the latest, not the first) | `::test_a_second_passing_screen_is_recorded_and_the_serving_build_alone_publishes_it` | 1 failed |
| The turn comparison after a second screen | `::test_a_turn_after_the_second_passing_screen_holds_publication_and_screens_again` | 1 failed |
| A claimed, unwritten check never published after its lesson went on | `::test_a_claimed_check_whose_file_was_not_written_is_never_published_after_its_lesson_went_on` | 1 failed |
| Inline-check feedback accounted | `::test_inline_feedback_that_gives_a_committed_vault_items_answer_makes_its_answer_not_cold`, `::test_feedback_after_a_generated_check_is_published_makes_its_answer_not_cold` | 2 failed |
| Probe feedback accounted | `::test_probe_feedback_that_gives_a_committed_vault_items_answer_makes_its_answer_not_cold` | 1 failed |
| Served probes' questions among the screen's texts | `::test_a_probe_whose_premise_gives_the_answer_exposes_the_check_answered_or_retired_unanswered` | 1 failed |
| Every served probe, whatever its later status (a retired one kept) | the same test | 1 failed |
| A probe item that cannot be read back fails the screen closed | `::test_a_served_probe_whose_item_cannot_be_read_back_fails_the_screen_closed` | 1 failed |
| No screen when the job writes a partial receipt's question | `::test_a_question_written_after_its_lesson_closed_is_still_screened_only_when_served` | 1 failed |
| Below the tag, the date's refusal for a written question (no late screen) | `::test_below_the_tag_a_written_question_whose_job_runs_after_its_date_is_missing` | 2 failed |
| The serving build asks for a written, due check's screen | `::test_phone_only_use_past_its_date_is_screened_and_served_without_a_receipt_or_boundary` | 1 failed |
| A waiting check never reads missing | `::test_written_and_not_screened_until_its_date_and_never_missing_meanwhile` | 1 failed |
| One pending screen per check | `::test_a_busy_serve_path_queues_one_screen_per_check` | 1 failed |
| The maintenance takes the fence's refusal | `test_teacher_te8a_sidecar_boundaries.py` | 4 failed (one per hook), 1 passed |
| The fence's refusal ends a boundary | `test_teacher_te8a_boundaries.py::test_the_writer_fence_stops_a_boundary_at_once` | 1 failed |
| A reserved-only offer prices no check | `::test_a_reserved_only_offer_prices_no_check_and_keeps_its_delivery_statistics` | 1 failed |
| A step writes no receipt | `::test_a_step_after_midnight_inside_one_sitting_writes_no_partial_receipt` | 1 failed |
| Authority at the writer | `::test_only_the_desktop_writes_a_partial_receipt` | 1 failed |
| A held item out of every new pick | `::test_a_held_item_is_out_of_a_new_nodes_pick_even_when_its_node_is_not_among_the_nodes` | 1 failed |
| TE8a-1, the reservation across lessons | `::test_two_lessons_on_one_topic_never_commit_the_same_pending_item`, `::test_availability_and_the_dry_minutes_leave_out_an_item_another_check_waits_on` | 2 failed |
| The lesson's own check left out of its protection digests | `::test_a_lesson_open_across_its_own_checks_publication_takes_its_next_step` | 1 failed |
| A stale resume card taken back | `::test_a_resume_cards_start_after_its_lesson_closed_is_taken_back` | 1 failed |
| The close's `fixed=` | the four resume-and-finish tests in `test_teacher_te8a_open_lessons.py` | 4 failed |
| Resume candidates | the two resume tests there | 2 failed |
| AD reads a partial node once | `test_teacher_te8a_ad_partial_receipts.py` with `adaptive_difficulty/lessons.py` at `cf8a42b4a1` | 2 failed, 2 passed |

## Tests

`tests/test_teacher_te8a_open_lessons.py` (15), `tests/test_teacher_te8a_boundaries.py` (12),
`tests/test_teacher_te8a_serve_screen.py` (16 functions, 17 cases), `tests/test_teacher_te8a_sidecar_boundaries.py` (5),
`tests/test_teacher_te8a_ad_partial_receipts.py` (4), `tests/test_lesson_partial_receipts_migration.py` (3). The spec's
§8.4 rows for D: an open lesson is a resume candidate and only it
(`test_an_open_lesson_is_a_resume_candidate_and_never_a_new_one`, the finished half in the same test); a resumed
lesson's partial receipt is never double-counted by AD (`test_a_resumed_and_finished_lesson_gives_ad_one_opportunity_per_
node`, `test_noticed_only_after_the_close_...`) nor by the lesson-weight fit
(`test_the_lesson_weight_fit_resolves_each_forecast_once_after_resuming_and_finishing`); delayed checks from a partial
receipt behave as TE6's (committed, generated, screened at serve, ready, exposed, missing when written too late; one due
Check once each). The other §8.4 rows (eve of exam, a lesson stopped after its first node, prerequisite LOs, RO6 once
per lesson) are TE8b's.

## Beside reveal adjudication (mvp-0.86, merged at `034fb46dc7`)

- The verdicts replace a display's ledger rows only for a judged tutor display (`reveal_verdicts.display_id` matched on
  the row's `question_event_id`). The lesson's own display rows (teacher turns, feedback, a probe's question; basis
  `lesson:<id>`, no `question_event_id`) are never judged and always count by their amounts, whatever the knowledge.
- A probe answer reads independence with both: the knowledge its stamped watermark records (main's) and its own
  question's reveals left out by their link to its attempt (`excluding_attempt_id`, TE8a's). The first chooses which
  verdicts apply to other displays; the second drops rows before any verdict is applied; neither touches the other's
  rows.
- A generated delayed check's answer is decided by `for_live_answer` with `decision_knowledge` of its draft (main's,
  unchanged here); TE8a's screen at serve reads the lesson's journal texts, never the reveal ledger or the verdicts, and
  nothing of TE8a reads `reveal_verdicts`.

## Judgment calls (for the owner)

1. **Lessons opened below the tag never write partial receipts.** The owner's open lessons from November stay as they
   are until closed (they are resume candidates). Writing partial receipts for them would date checks from activity
   weeks old. Owner's call if they should get one (dated, say, from the upgrade).
2. **Activity is turns and foreground screen intervals.** A check's date counts from the later of the lesson's last
   turn and its screen's last foreground interval.
3. **A boundary receipts what landed, whatever the sitting.** A receipt written while the learner is still in the lesson
   (a session starting with the lesson on screen, a plan built mid-lesson) dates its checks from that moment's last
   activity; the lesson's later steps commit only new nodes. No sitting is inferred.
4. **A vault check committed by a partial receipt is not screened again.** Its item is reserved, so the lesson never
   picks or checks with it; every display that gives its answer away (a teacher turn, a figure, a check's or probe's
   feedback) is recorded on the reveal ledger (`record_lesson_display`, basis `lesson:<id>`), so a later answer to it is
   not cold. What remains is the lesson showing the item's question without its answer (the teacher's guard does not
   hold a pending vault check); the check is then still asked. Screening vault checks at serve would need a door on the
   ordinary Check once path; not built.
5. **A screen failure at serve records `exposed`**, whatever the gate (`uncertain` and
   `displayed_content_unrecoverable` included): the delivery reader counts it as `generated_exposed`, a failure of
   delivery, never a wrong answer. At a close's screen (a check the close committed) a failure stays TE6's `missing`.
6. **After a generated check is published** its own open lesson's displays that give its answer away are item-specific
   reveals (the orchestrator's call), read by `attempts.delayed_check_exposure` (its first read counts the committing
   lesson's reveals on the check's own item); the committing lesson's displays stay out of its topic-level read only.
   Displays between a claim and its file never publish it (the turn rule holds to the file).
7. **A resume candidate's predicted success** is its first LO's (the one it opened on); its minutes and committed check
   in the objective's single offer are a new lesson's (TE8b gives it the remaining nodes as steps).
8. **A "Not now" on a resume card** counts as a decline of the lesson's LOs (the decline rule is per offered LO), so new
   lessons on them are muted too while the recovery runs.
9. **TE6's rule that another lesson's inline check on the topic exposes a ready check** stays as built at mvp-0.80;
   whether it should become a recorded fact is the owner's call.

## What TE8b needs next

The resume candidate's remaining nodes as `LESSON` steps under one acceptance, with landing probabilities and the
minutes of what remains; the acceptance model's `continuation` term (seeded at no effect: resume cards drawn from
mvp-0.87 already carry `reason: resume` for it to learn from); several lesson candidates valued by the objective
(today one offer is pre-selected by TE1b's staged value, the resume candidate among them); a resume offer's committed
check should be the remaining nodes', not one retention check on the first LO.

## Open

- Ledger **TE8a-1**: fixed (the reservation across lessons).

## Not verified

The full suite (the orchestrator's, at landing); the desktop with a resume card (no TS changed); an owner copy (the
procedure's commands were checked on the head fixture only); vitest and typecheck (no TS change); mobile (no DTO on
the phone changed); runtime cost of the screen at serve (it reads one lesson's journal per due check, in the job).
