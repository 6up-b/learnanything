---
title: "learnloop.scheduling.lesson_delayed"
type: "module-reference"
status: "current"
refactor_status: "ACTIVE"
version: "1.0.0"
source_path: "src/learnloop/scheduling/lesson_delayed.py"
source_paths:
  - "src/learnloop/scheduling/lesson_delayed.py"
generated: true
generated_at: "2026-11-02"
package: "learnloop.scheduling"
layer: "domain"
concepts:
  - "Learning System"
workflows:
  - "Start a Learning Cycle"
  - "Continue a Learning Cycle"
aliases:
  - "learnloop.scheduling.lesson_delayed module"
  - "src/learnloop/scheduling/lesson_delayed.py"
tags:
  - "docs/module"
  - "architecture/reference"
  - "refactor/active"
  - "layer/domain"
  - "package/learnloop-scheduling"
---

# `learnloop.scheduling.lesson_delayed`

> [!info] Generated source reference
> Facts in this note are generated from the Python AST and repository tests, at the commit in [[Reference/_generated|Generated Reference Provenance]]. Purpose and change guidance are conservative inferences from those facts. Regenerate with `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_generate.py`; do not hand-edit generated sections.

Up: [[Reference/Modules/learnloop/scheduling/_package|learnloop.scheduling]] · Root: [[Module Catalog]] · Jump to [[#Public API|API]], [[#Who imports or calls it|callers]], [[#Tests that define behavior|tests]], or [[#Modification guidance|change guidance]].

## Why this module exists

`learnloop.scheduling.lesson_delayed` exists within [[Reference/Modules/learnloop/scheduling/_package|learnloop.scheduling]] to own the behavior summarized by its module contract: The lessons' delayed-check ledger as the serving doors read it (migration 279).

The authoritative system-level explanation remains in [[Learning System]]; this note records where this source module participates rather than restating those concepts.

^module-purpose

## Source facts

| Fact | Value |
|---|---|
| Source | [src/learnloop/scheduling/lesson_delayed.py](../../../../../../src/learnloop/scheduling/lesson_delayed.py) |
| Source lines | 393 |
| Owning package | [[Reference/Modules/learnloop/scheduling/_package|learnloop.scheduling]] |
| Architecture layer | `domain` |
| Refactor status | `ACTIVE` |

## Public API

- `class DelayedCheck` ([source](../../../../../../src/learnloop/scheduling/lesson_delayed.py), line 43) — One check's events folded: its source, draw, question, commitment and date.
  - `item_id(self) -> str | None` (line 55; public)
  - `commitment_id(self) -> str | None` (line 62; public)
  - `due(self) -> str | None` (line 67; public)
  - `committed_at(self) -> str | None` (line 72; public)
  - `served_at(self) -> str | None` (line 77; public)
  - `ready_at(self) -> str | None` (line 82; public)
  - `assigned(self) -> dict[str, Any]` (line 87; public) — The draw's assignment as it was made (immutable): the arm and its propensity.
  - `realized(self, entry: Mapping[str, Any] | None=None) -> dict[str, Any]` (line 92; public) — What was served and its distribution: the assignment, unless the close's fallback decided (a vault draw with no vault item left: generated with certainty, ``entry['realized']`` or a generated event's source).
  - `recorded_state(self) -> tuple[str, str | None]` (line 102; public) — The state the events alone say, with its reason (``answered`` needs the attempt ledger: :func:`state`).
- `checks(repository: Any, lesson_id: str | None=None, *, item_id: str | None=None, until: str | None=None) -> dict[tuple[str, str, str], DelayedCheck]` ([source](../../../../../../src/learnloop/scheduling/lesson_delayed.py), line 113) — Every check's events folded, by ``(lesson, node, purpose)``, as recorded by ``until`` (all when None); {} before migration 279.
- `check_of(repository: Any, lesson_id: str, node_id: str, purpose: str=PURPOSE) -> DelayedCheck | None` ([source](../../../../../../src/learnloop/scheduling/lesson_delayed.py), line 136)
- `write_event(repository: Any, *, algorithm_version: str, lesson_id: str, node_id: str, learning_object_id: str, event: str, source: str, item_id: str | None=None, commitment_id: str | None=None, job_id: str | None=None, due: str | None=None, reason: str | None=None, detail: Mapping[str, Any] | None=None, clock: Clock | None=None) -> bool` ([source](../../../../../../src/learnloop/scheduling/lesson_delayed.py), line 140) — One event, at most once per kind and check (a retried write is a no-op, False).
- `answer_after(repository: Any, item_id: str, after: str | None, *, until: str | None=None, known: str='created_at') -> dict[str, Any] | None` ([source](../../../../../../src/learnloop/scheduling/lesson_delayed.py), line 154) — The question's first attempt at or after ``after`` (its one administration's answer), or None.
- `past(due: str, now: str) -> bool` ([source](../../../../../../src/learnloop/scheduling/lesson_delayed.py), line 174) — The check's day has ended: ``due`` is a date (the first day it may be served).
- `state(repository: Any, check: DelayedCheck, *, due: str | None=None, now: str | None=None, entry: Mapping[str, Any] | None=None, known: str='created_at') -> dict[str, Any]` ([source](../../../../../../src/learnloop/scheduling/lesson_delayed.py), line 182) — What a reader shows: the state and its reason, the question, the commitment, the date and the answer.
- `waits_for_serve_screen(check: DelayedCheck) -> bool` ([source](../../../../../../src/learnloop/scheduling/lesson_delayed.py), line 208) — Open lessons: a question written (admitted) at the open-lessons tag and not screened yet waits for the screen its serve asks for (``scheduling.lesson_delayed_serve``): never ``missing`` for that alone, however late, and never served before it.
- `exposure_end(check: DelayedCheck, *, observed: Mapping[str, Any] | None, why: str, writer: str, algorithm_version: str | None) -> Any` ([source](../../../../../../src/learnloop/scheduling/lesson_delayed.py), line 219) — The record of what ended ``check`` (``attempts.check_end_records``), built from what the deciding read saw (``observed``, filled by :func:`exposure_since`): no second reading, so nothing that arrived after the decision is attributed to it and the end's lock is held no longer for…
- `write_end(repository: Any, check: DelayedCheck, event: str, build: Any, fallback: Any=None) -> None` ([source](../../../../../../src/learnloop/scheduling/lesson_delayed.py), line 230) — The record ``build()`` returns (``fallback(error)`` when it raises), pointed at the check's ``event`` row and given that row's instant when it names none, written in the caller's transaction (the end's own).
- `exposure_since(repository: Any, check: DelayedCheck, *, now: str, observed: dict[str, Any] | None=None) -> str | None` ([source](../../../../../../src/learnloop/scheduling/lesson_delayed.py), line 251) — Why a check can no longer be taken cold at ``now``, or None: the one rule (``attempts.delayed_check_exposure.topic_exposure``), from the check's commitment.
- `current_state(repository: Any, check: DelayedCheck, *, now: str, entry: Mapping[str, Any] | None=None, known: str='created_at') -> dict[str, Any]` ([source](../../../../../../src/learnloop/scheduling/lesson_delayed.py), line 264) — The one current reading of a check: :func:`state` as recorded, and ``exposed`` (reason, ``recorded: False``) when a ready, unanswered question's topic was shown since its commitment and no door or worker has recorded it yet.
- `lifecycle(repository: Any, lesson_id: str, entries: Sequence[Mapping[str, Any]], *, now: str) -> list[dict[str, Any]]` ([source](../../../../../../src/learnloop/scheduling/lesson_delayed.py), line 278) — Each of a closed lesson's delayed checks as a reader shows it now: purpose, LO, date, source, state and reason; never its question, key or item.
- `record_exposures(repository: Any, *, algorithm_version: str, clock: Clock | None=None) -> int` ([source](../../../../../../src/learnloop/scheduling/lesson_delayed.py), line 302) — Withdraw every ready, unanswered generated question whose topic was shown since its commitment, recording ``exposed`` (the delayed checks' worker calls this, the authorized writer of their lifecycle, so the readers that leave an exposed question out of every queue never wait for…
- `due_now(check: DelayedCheck, now: str) -> bool` ([source](../../../../../../src/learnloop/scheduling/lesson_delayed.py), line 333)
- `due_items(repository: Any, *, now: str) -> frozenset[str]` ([source](../../../../../../src/learnloop/scheduling/lesson_delayed.py), line 337) — The generated questions whose own Check once may serve them now: ready, on or after the date, unanswered and not exposed.
- `serve_refusal(repository: Any, item_id: str, *, clock: Clock | None=None) -> str | None` ([source](../../../../../../src/learnloop/scheduling/lesson_delayed.py), line 353) — A door's verdict for a generated delayed check: None when its own Check once may serve it now (the caller then takes the generated probe's first-serve claim, which decides a re-open), else why not.

### Module constants

- `PURPOSE` ([src/learnloop/scheduling/lesson_delayed.py](../../../../../../src/learnloop/scheduling/lesson_delayed.py), line 27)
- `SERVED` ([src/learnloop/scheduling/lesson_delayed.py](../../../../../../src/learnloop/scheduling/lesson_delayed.py), line 31)
- `STATES` ([src/learnloop/scheduling/lesson_delayed.py](../../../../../../src/learnloop/scheduling/lesson_delayed.py), line 33)
- `VAULT_ITEM_GONE` ([src/learnloop/scheduling/lesson_delayed.py](../../../../../../src/learnloop/scheduling/lesson_delayed.py), line 35)
- `NOT_WRITTEN_BY_ITS_DATE` ([src/learnloop/scheduling/lesson_delayed.py](../../../../../../src/learnloop/scheduling/lesson_delayed.py), line 37)
- `CONTENT_GONE` ([src/learnloop/scheduling/lesson_delayed.py](../../../../../../src/learnloop/scheduling/lesson_delayed.py), line 39)

### Explicit exports

`__all__` declares:

- `ADMITTED`
- `ANSWERED`
- `BEING_WRITTEN`
- `COMMITTED`
- `CONTENT_GONE`
- `DelayedCheck`
- `EXPOSED`
- `GENERATED`
- `MISSING`
- `NOT_WRITTEN_BY_ITS_DATE`
- `PURPOSE`
- `READY`
- `SERVED`
- `STATES`
- `VAULT`
- `VAULT_ITEM_GONE`
- `answer_after`
- `check_of`
- `checks`
- `current_state`
- `due_items`
- `due_now`
- `exposure_end`
- `lifecycle`
- `record_exposures`
- `exposure_since`
- `write_end`
- `past`
- `serve_refusal`
- `state`
- `waits_for_serve_screen`
- `write_event`

## Internal implementation anchors

No private top-level function or class definition is declared in this file.

## Who imports or calls it

> [!note] Static evidence boundary
> “Calls” below means a direct call through a statically imported name that the AST can resolve. Registry, entry-point, reflection, and string-based dispatch can add runtime consumers.

- [[Reference/Modules/learnloop/daily_plan/check_delivery|learnloop.daily_plan.check_delivery]] — imports `module`; statically calls `checks`, `current_state`
- [[Reference/Modules/learnloop/followup_run/jobs|learnloop.followup_run.jobs]] — imports `record_exposures`; statically calls `record_exposures`
- [[Reference/Modules/learnloop/scheduling/frame_constraints|learnloop.scheduling.frame_constraints]] — imports `due_items`; statically calls `due_items`
- [[Reference/Modules/learnloop/scheduling/lesson_delayed_serve|learnloop.scheduling.lesson_delayed_serve]] — imports `module`; statically calls `answer_after`, `checks`, `due_now`, `exposure_end`, `exposure_since`, `write_end`, `write_event`
- [[Reference/Modules/learnloop/scheduling/serving_exclusions|learnloop.scheduling.serving_exclusions]] — imports `due_items`; statically calls `due_items`
- [[Reference/Modules/learnloop/teacher/delayed_drain|learnloop.teacher.delayed_drain]] — imports `module`; statically calls `checks`, `due_now`
- [[Reference/Modules/learnloop/teacher/delayed_generated|learnloop.teacher.delayed_generated]] — imports `ADMITTED`, `ANSWERED`, `BEING_WRITTEN`, `COMMITTED`, `DelayedCheck`, `EXPOSED`, `GENERATED`, `MISSING`, `PURPOSE`, `READY`, `SERVED`, `STATES`, `VAULT`, `check_of`, `checks`, `past`, `state`, `write_end`, `write_event`; statically calls `check_of`, `state`, `write_end`, `write_event`
- [[Reference/Modules/learnloop/teacher/service|learnloop.teacher.service]] — imports `module`; statically calls `lifecycle`
- [[Reference/Modules/learnloop_sidecar/serving|learnloop_sidecar.serving]] — imports `serve_refusal`; statically calls `serve_refusal`

## Dependencies

### LearnLoop dependencies

- [[Reference/Modules/learnloop/algorithm_versions|learnloop.algorithm_versions]] — imports `open_lessons_on`; calls `open_lessons_on`
- [[Reference/Modules/learnloop/attempts/check_end_records|learnloop.attempts.check_end_records]] — imports `module`; calls `event_row`, `exposure_end`, `quietly`, `record_quietly`
- [[Reference/Modules/learnloop/attempts/delayed_check_exposure|learnloop.attempts.delayed_check_exposure]] — imports `READ_LATER`, `topic_exposure`; calls `topic_exposure`
- [[Reference/Modules/learnloop/clock|learnloop.clock]] — imports `Clock`, `parse_utc`, `utc_now_iso`; calls `parse_utc`, `utc_now_iso`
- [[Reference/Modules/learnloop/db/stores/lessons|learnloop.db.stores.lessons]] — imports `module`; calls `delayed_events`, `insert_delayed_event`
- [[Reference/Modules/learnloop/followup_serve/identity|learnloop.followup_serve.identity]] — imports `module`; calls `closed_probe_ids`, `withdraw`

### Platform and third-party dependencies

- Standard library: `__future__`, `collections`, `dataclasses`, `datetime`, `typing`
- Third party: none imported directly

## Larger workflow participation

Use this module in context through:

- [[Start a Learning Cycle]]
- [[Continue a Learning Cycle]]

Static participation evidence comes from [[Reference/Modules/learnloop/daily_plan/check_delivery|learnloop.daily_plan.check_delivery]], [[Reference/Modules/learnloop/followup_run/jobs|learnloop.followup_run.jobs]], [[Reference/Modules/learnloop/scheduling/frame_constraints|learnloop.scheduling.frame_constraints]], [[Reference/Modules/learnloop/scheduling/lesson_delayed_serve|learnloop.scheduling.lesson_delayed_serve]], [[Reference/Modules/learnloop/scheduling/serving_exclusions|learnloop.scheduling.serving_exclusions]] and 4 more.

The workflow notes own end-to-end sequencing; this reference owns only the module-level source map, contracts, and change surface.

## Tests that define behavior

- [tests/lesson_steps_ls6b_helpers.py](../../../../../../tests/lesson_steps_ls6b_helpers.py) — direct import
- [tests/protection_matrix_helpers.py](../../../../../../tests/protection_matrix_helpers.py) — direct import
- [tests/teacher_te6_helpers.py](../../../../../../tests/teacher_te6_helpers.py) — direct import
- [tests/test_assessment_hold_readers.py](../../../../../../tests/test_assessment_hold_readers.py) — direct import
  - `test_a_pending_import_check_on_an_item_held_for_good_ends_not_verified`
- [tests/test_check_end_records.py](../../../../../../tests/test_check_end_records.py) — direct import
  - `test_a_cause_arriving_after_the_decision_is_not_attributed_to_it`
  - `test_a_claimed_check_whose_journal_moved_names_a_reply_only_when_one_was_displayed`
  - `test_a_committing_lessons_reply_on_the_checks_own_item_decides_alone`
  - `test_a_door_records_the_cause_it_never_stored_before`
  - `test_a_failed_read_for_the_record_records_the_error_and_the_end_stands`
  - `test_a_later_branch_whose_read_fails_leaves_decided_alone_unknown_and_the_end_standing`
  - `test_a_refused_record_leaves_every_ledger_writers_end_committed`
  - `test_a_topic_decision_names_the_branch_read_before_it_and_its_total`
  - `test_long_id_lists_are_capped_with_their_overflow_counted`
  - `test_rebuild_replay_shadow_migration_and_upgrade_end_no_check_and_write_no_record`
  - `test_records_hold_ids_and_codes_only`
  - `test_retaught_checks_are_read_up_to_the_cap_with_their_count`
  - `test_retention_keeps_the_end_records_facts_and_prunes_the_others`
  - `test_the_decision_with_its_evidence_is_the_decision_without_it_on_every_fixture`
  - `test_the_serving_build_records_its_after_close_decision_at_the_instant_that_read_used`
  - `test_the_stage_records_read_only_sql_counts_ends_and_unknowns_as_written`
  - `test_the_worker_records_the_deciding_branch_and_the_later_branches_that_also_held`
  - `test_why_item_shows_the_records_by_subject`
  - `test_writing_a_record_draws_no_id_from_the_decisions_stream`
- [tests/test_check_end_screen_records.py](../../../../../../tests/test_check_end_screen_records.py) — direct import
  - `test_a_refused_close_screen_record_leaves_the_check_missing`
  - `test_a_refused_screen_record_leaves_the_screens_end_committed`
  - `test_a_screen_at_serve_records_its_turns_and_the_same_inputs_as_its_last_pass`
  - `test_a_screen_at_the_close_records_its_gate_and_its_inputs_from_the_close`
- [tests/test_lesson_reply_report.py](../../../../../../tests/test_lesson_reply_report.py) — direct import
  - `test_a_check_and_its_later_primed_answer_appear_in_both_lists_and_the_words_say_not_to_add_them`
  - `test_an_answer_in_the_checks_start_second_or_its_ends_second_is_unknown_fraction_or_not`
  - `test_an_answer_that_happened_while_the_check_stood_counts_however_late_it_was_imported`
  - `test_an_attempt_in_the_same_second_as_the_end_makes_it_unknown`
  - `test_different_unopened_replies_behind_each_branch_account_for_it_jointly_not_as_the_same_ones`
  - `test_no_route_on_an_answer_to_a_check_ended_earlier_or_an_unreadable_payload_cannot_be_attributed`
  - `test_re_teaching_by_another_lessons_unopened_check_is_attributed_from_its_check_ids`
  - `test_recorded_exposure_ends_are_classified_alone_not_alone_and_unknown_from_their_records`
  - `test_the_words_state_the_proxys_limits_and_the_teacher_report_carries_them`
- [tests/test_lesson_steps_ls6a_drain.py](../../../../../../tests/test_lesson_steps_ls6a_drain.py) — direct import
  - `test_a_check_its_screen_rejects_is_recorded_exposed_and_the_step_goes_on`
  - `test_a_check_whose_lesson_moved_after_its_screen_is_screened_again_before_publication`
  - `test_a_crash_between_claim_and_file_is_repaired_before_the_next_turn`
  - `test_a_failing_file_write_leaves_the_check_claimed_and_the_step_goes_on`
  - `test_a_written_check_is_screened_and_published_at_the_next_admission_before_its_first_write`
  - `test_an_unfinished_check_is_left_to_its_job`
  - `test_another_lessons_admission_drains_the_check`
  - `test_one_check_that_cannot_be_drained_never_stops_the_others`
  - `test_the_screen_job_waits_beside_a_running_step`
- [tests/test_lesson_steps_ls6a_edges.py](../../../../../../tests/test_lesson_steps_ls6a_edges.py) — direct import
  - `test_a_terminal_exposure_keeps_its_event_and_the_rows_that_caused_it`
  - `test_the_screen_job_waits_when_the_lock_cannot_be_opened`
- [tests/test_teacher_te6_author_failures.py](../../../../../../tests/test_teacher_te6_author_failures.py) — direct import
  - `test_a_malformed_author_answer_leaves_no_word_of_it_in_logs_rows_or_ledger`
- [tests/test_teacher_te6_coldness.py](../../../../../../tests/test_teacher_te6_coldness.py) — direct import
  - `test_an_exposure_between_opening_and_submitting_makes_the_answer_primed_and_the_check_exposed`
  - `test_another_lesson_on_the_lo_before_the_question_was_ready_exposes_it`
  - `test_the_committing_lessons_own_display_is_the_screens_not_an_exposure`
- [tests/test_teacher_te6_content_access.py](../../../../../../tests/test_teacher_te6_content_access.py) — direct import
- [tests/test_teacher_te6_delayed_check_walk.py](../../../../../../tests/test_teacher_te6_delayed_check_walk.py) — direct import
  - `test_a_delayed_checks_question_key_and_rubric_reach_no_reader_until_answered`
- [tests/test_teacher_te6_delayed_doors.py](../../../../../../tests/test_teacher_te6_delayed_doors.py) — direct import
  - `test_after_its_answer_it_is_closed_everywhere_and_stays_closed_after_sync_and_rebuild`
  - `test_an_exposure_since_it_was_ready_withdraws_it_unserved`
  - `test_before_its_date_it_is_sealed_and_no_build_publishes_it`
- [tests/test_teacher_te6_delayed_evidence.py](../../../../../../tests/test_teacher_te6_delayed_evidence.py) — direct import
  - `test_a_missing_generated_check_is_a_delivery_failure`
  - `test_the_routers_population_sees_a_generated_check_once_it_is_ready`
- [tests/test_teacher_te6_delayed_generated.py](../../../../../../tests/test_teacher_te6_delayed_generated.py) — direct import
  - `test_a_blank_criterion_id_twice_leaves_the_check_missing_with_its_reason`
  - `test_a_generated_check_is_committed_at_landing_written_screened_at_close_and_ready`
  - `test_a_question_still_unwritten_after_its_date_reads_missing`
  - `test_a_question_the_lesson_gave_away_is_refused_and_the_check_is_missing`
  - `test_a_question_written_after_the_close_is_screened_as_it_lands`
  - `test_a_vault_draw_commits_the_vault_item_and_records_it`
  - `test_an_empty_question_is_corrected_once_through_the_shared_contract_step`
  - `test_teaching_after_the_question_exists_may_not_give_its_answer_away`
  - `test_with_the_plan_route_down_the_job_waits_without_spending_a_run_until_the_date`
- [tests/test_teacher_te6_job_handoffs.py](../../../../../../tests/test_teacher_te6_job_handoffs.py) — direct import
  - `test_a_close_during_authoring_hands_the_question_to_the_screen`
  - `test_a_vault_draw_whose_item_is_gone_keeps_its_assignment_and_records_the_realized_source`
  - `test_an_admitted_question_left_unscreened_is_screened_without_another_author_call`
- [tests/test_teacher_te6_lifecycle.py](../../../../../../tests/test_teacher_te6_lifecycle.py) — direct import
  - `test_an_exposure_is_recorded_by_the_worker_and_delivery_stops_counting_it_pending`
  - `test_the_lesson_view_shows_each_check_from_the_current_reader`
- [tests/test_teacher_te6_opaque_metadata.py](../../../../../../tests/test_teacher_te6_opaque_metadata.py) — direct import
  - `test_the_authors_labels_stay_inside_the_seal`
- [tests/test_teacher_te6_publication.py](../../../../../../tests/test_teacher_te6_publication.py) — direct import
  - `test_a_check_whose_learning_object_left_the_vault_is_missing_and_today_still_builds`
  - `test_a_learning_object_unreadable_for_a_moment_is_retried_not_recorded_missing`
  - `test_a_lost_file_is_not_repaired_once_the_check_is_exposed`
  - `test_a_served_checks_administration_survives_a_moment_its_learning_object_is_unreadable`
  - `test_an_exposure_recorded_after_the_build_read_the_check_is_never_published_over`
  - `test_an_exposure_recorded_after_the_claim_keeps_the_file_unwritten`
- [tests/test_teacher_te6_published_doors.py](../../../../../../tests/test_teacher_te6_published_doors.py) — direct import
  - `test_once_answered_the_tutor_and_ad_see_it_again`
- [tests/test_teacher_te6_retry_and_exposure.py](../../../../../../tests/test_teacher_te6_retry_and_exposure.py) — direct import
  - `test_a_later_answer_never_changes_an_earlier_delivery_reading`
  - `test_a_recorded_exposure_holds_in_the_answers_transaction`
  - `test_a_retry_that_read_the_check_before_the_close_never_screens_it_again`
  - `test_an_answer_edited_after_the_key_was_shown_is_exposed`
  - `test_an_answer_edited_after_the_key_was_shown_stays_exposed_however_long_it_waited`
  - `test_exposure_while_the_lesson_is_open_is_cumulative_over_the_window`
  - `test_one_small_reveal_while_the_lesson_is_open_does_not_expose_it`
  - `test_the_self_grade_of_the_frozen_unchanged_submission_is_not_an_exposure`
- [tests/test_teacher_te6_screen.py](../../../../../../tests/test_teacher_te6_screen.py) — direct import
  - `test_a_question_on_fresh_objects_with_a_measurable_key_still_passes`
  - `test_an_uncertain_check_is_in_the_lesson_view_as_missing_with_its_reason`
  - `test_where_the_stand_in_cannot_establish_independence_the_screen_is_uncertain`
- [tests/test_teacher_te8a_boundaries.py](../../../../../../tests/test_teacher_te8a_boundaries.py) — direct import
  - `test_a_lesson_open_across_its_own_checks_publication_takes_its_next_step`
- [tests/test_teacher_te8a_open_lessons.py](../../../../../../tests/test_teacher_te8a_open_lessons.py) — direct import
  - `test_a_boundary_days_later_dates_its_checks_in_the_past_and_they_behave_as_te6s`
  - `test_a_lesson_left_open_writes_one_partial_receipt_with_its_landed_node_and_its_check`
  - `test_a_write_that_fails_never_fails_its_boundary_and_the_next_boundary_writes_it`
- [tests/test_teacher_te8a_serve_screen.py](../../../../../../tests/test_teacher_te8a_serve_screen.py) — direct import
  - `test_a_check_the_probes_solution_gives_away_is_still_refused_once_the_probes_item_is_back`
  - `test_a_claimed_check_whose_file_was_not_written_is_never_published_after_its_lesson_went_on`
  - `test_a_closed_lessons_check_its_close_could_not_compare_is_screened_again_at_serve`
  - `test_a_display_after_its_screen_sends_it_back_and_a_given_away_check_is_exposed_never_served`
  - `test_a_probe_whose_premise_gives_the_answer_exposes_the_check_answered_or_retired_unanswered`
  - `test_a_question_written_after_its_lesson_closed_is_still_screened_only_when_served`
  - `test_a_second_passing_screen_is_recorded_and_the_serving_build_alone_publishes_it`
  - `test_a_served_probe_whose_item_cannot_be_read_back_leaves_the_check_unserved_and_screened_again`
  - `test_a_turn_after_the_second_passing_screen_holds_publication_and_screens_again`
  - `test_below_the_tag_a_written_question_whose_job_runs_after_its_date_is_missing`
  - `test_feedback_on_an_inline_check_that_states_the_answer_exposes_the_delayed_check`
  - `test_phone_only_use_past_its_date_is_screened_and_served_without_a_receipt_or_boundary`
  - `test_with_no_display_after_its_screen_the_check_is_served`
  - `test_written_and_not_screened_until_its_date_and_never_missing_meanwhile`

## Modification guidance

- Change lesson delayed policy here when scheduling owns the invariant; expose cross-domain use through public names and avoid new private or function-local dependency edges.
- Run the directly importing tests below, then the architecture/import-linter checks when imports or public ownership change.
- Treat `__all__` as an intentional compatibility surface and update consumers and documentation when it changes.

### Regeneration and review checklist

1. Modify [src/learnloop/scheduling/lesson_delayed.py](../../../../../../src/learnloop/scheduling/lesson_delayed.py) and its owning tests.
2. Regenerate [[Module Catalog]] so imports, symbols, source provenance, and test anchors remain current.
3. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_validate.py`.
4. If ownership or workflow behavior changed, update the linked canonical concept or workflow note—not a duplicate explanation here.
