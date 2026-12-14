---
title: "learnloop.db.stores.lessons"
type: "module-reference"
status: "current"
refactor_status: "ACTIVE"
version: "1.0.0"
source_path: "src/learnloop/db/stores/lessons.py"
source_paths:
  - "src/learnloop/db/stores/lessons.py"
generated: true
generated_at: "2026-11-02"
package: "learnloop.db.stores"
layer: "infrastructure"
concepts:
  - "State and Persistence"
  - "Architecture Overview"
workflows:
  - "Inspect Persistent State"
  - "Doctor Migrations and Recovery"
aliases:
  - "learnloop.db.stores.lessons module"
  - "src/learnloop/db/stores/lessons.py"
tags:
  - "docs/module"
  - "architecture/reference"
  - "refactor/active"
  - "layer/infrastructure"
  - "package/learnloop-db-stores"
---

# `learnloop.db.stores.lessons`

> [!info] Generated source reference
> Facts in this note are generated from the Python AST and repository tests, at the commit in [[Reference/_generated|Generated Reference Provenance]]. Purpose and change guidance are conservative inferences from those facts. Regenerate with `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_generate.py`; do not hand-edit generated sections.

Up: [[Reference/Modules/learnloop/db/stores/_package|learnloop.db.stores]] · Root: [[Module Catalog]] · Jump to [[#Public API|API]], [[#Who imports or calls it|callers]], [[#Tests that define behavior|tests]], or [[#Modification guidance|change guidance]].

## Why this module exists

`learnloop.db.stores.lessons` exists within [[Reference/Modules/learnloop/db/stores/_package|learnloop.db.stores]] to own the behavior summarized by its module contract: Teacher lesson persistence (migration 234).

The authoritative system-level explanation remains in [[State and Persistence]], [[Architecture Overview]]; this note records where this source module participates rather than restating those concepts.

^module-purpose

## Source facts

| Fact | Value |
|---|---|
| Source | [src/learnloop/db/stores/lessons.py](../../../../../../../src/learnloop/db/stores/lessons.py) |
| Source lines | 501 |
| Owning package | [[Reference/Modules/learnloop/db/stores/_package|learnloop.db.stores]] |
| Architecture layer | `infrastructure` |
| Refactor status | `ACTIVE` |

## Public API

- `payload_hash(payload: Any) -> str` ([source](../../../../../../../src/learnloop/db/stores/lessons.py), line 30)
- `insert_lesson(connection: sqlite3.Connection, row: Mapping[str, Any]) -> str` ([source](../../../../../../../src/learnloop/db/stores/lessons.py), line 34)
- `close_lesson(connection: sqlite3.Connection, lesson_id: str, *, reason: str, closed_at: str) -> bool` ([source](../../../../../../../src/learnloop/db/stores/lessons.py), line 46)
- `lesson(connection: sqlite3.Connection, lesson_id: str) -> dict[str, Any] | None` ([source](../../../../../../../src/learnloop/db/stores/lessons.py), line 53)
- `lessons_on(connection: sqlite3.Connection, learning_object_ids: Sequence[str], *, closed_only: bool=True, exclude: str | None=None) -> list[dict[str, Any]]` ([source](../../../../../../../src/learnloop/db/stores/lessons.py), line 64) — Lessons whose LOs meet ``learning_object_ids``, newest first.
- `next_seq(connection: sqlite3.Connection, lesson_id: str) -> int` ([source](../../../../../../../src/learnloop/db/stores/lessons.py), line 85)
- `append_turn(connection: sqlite3.Connection, *, lesson_id: str, actor: str, action: str, validation: str, refs: Mapping[str, Any] | None, payload: Any, created_at: str) -> dict[str, Any]` ([source](../../../../../../../src/learnloop/db/stores/lessons.py), line 90)
- `turns(connection: sqlite3.Connection, lesson_id: str) -> list[dict[str, Any]]` ([source](../../../../../../../src/learnloop/db/stores/lessons.py), line 106)
- `insert_plan(connection: sqlite3.Connection, *, lesson_id: str, outline: Any, created_at: str) -> int` ([source](../../../../../../../src/learnloop/db/stores/lessons.py), line 121)
- `plans(connection: sqlite3.Connection, lesson_id: str) -> list[dict[str, Any]]` ([source](../../../../../../../src/learnloop/db/stores/lessons.py), line 131)
- `insert_check(connection: sqlite3.Connection, row: Mapping[str, Any]) -> str` ([source](../../../../../../../src/learnloop/db/stores/lessons.py), line 138)
- `checks(connection: sqlite3.Connection, lesson_id: str) -> list[dict[str, Any]]` ([source](../../../../../../../src/learnloop/db/stores/lessons.py), line 153)
- `insert_receipt(connection: sqlite3.Connection, *, lesson_id: str, version: str, close_reason: str, receipt: Mapping[str, Any], created_at: str) -> None` ([source](../../../../../../../src/learnloop/db/stores/lessons.py), line 163)
- `receipt(connection: sqlite3.Connection, lesson_id: str) -> dict[str, Any] | None` ([source](../../../../../../../src/learnloop/db/stores/lessons.py), line 170)
- `partial_present(connection: sqlite3.Connection) -> bool` ([source](../../../../../../../src/learnloop/db/stores/lessons.py), line 182)
- `insert_partial_receipt(connection: sqlite3.Connection, *, lesson_id: str, seq: int, version: str, session_ended_at: str, receipt: Mapping[str, Any], algorithm_version: str, created_at: str) -> bool` ([source](../../../../../../../src/learnloop/db/stores/lessons.py), line 187) — One boundary's partial receipt; False when the lesson's receipt for that ``seq`` exists (another boundary at the same turn wrote it first: the table's UNIQUE key).
- `partial_receipts(connection: sqlite3.Connection, lesson_id: str) -> list[dict[str, Any]]` ([source](../../../../../../../src/learnloop/db/stores/lessons.py), line 201) — A lesson's partial receipts, oldest first, each with ``receipt`` parsed; [] before migration 282.
- `partial_retention_dues(connection: sqlite3.Connection) -> dict[tuple[str, str], str]` ([source](../../../../../../../src/learnloop/db/stores/lessons.py), line 217) — Every retention check a partial receipt committed, ``(lesson id, node id) -> due`` ({} before migration 282): the checks screened when they are served (``scheduling.lesson_delayed_serve``).
- `insert_delayed_screen(connection: sqlite3.Connection, *, lesson_id: str, node_id: str, item_id: str, turn: int, verdict: str, screen: Mapping[str, Any], algorithm_version: str, created_at: str) -> bool` ([source](../../../../../../../src/learnloop/db/stores/lessons.py), line 235) — One screen at serve of a partial receipt's generated check; False when that check has one at that turn.
- `latest_passing_screen(connection: sqlite3.Connection, lesson_id: str, node_id: str) -> int | None` ([source](../../../../../../../src/learnloop/db/stores/lessons.py), line 247) — The lesson turn its latest passing screen at serve read, for a partial receipt's generated check; None when it has none (or before migration 282).
- `receipt_check_entries(connection: sqlite3.Connection, *, until: str) -> list[tuple[str, str, list[dict[str, Any]]]]` ([source](../../../../../../../src/learnloop/db/stores/lessons.py), line 259) — Every receipt written by ``until`` that commits delayed checks, oldest first: ``(lesson id, after, entries)``, ``after`` the instant from which an attempt on an entry's item answers it (the lesson's close for a final receipt, its write for a partial one).
- `pending_delayed_checks(connection: sqlite3.Connection, *, at: str, config: Any=None) -> list[dict[str, Any]]` ([source](../../../../../../../src/learnloop/db/stores/lessons.py), line 289) — Teacher TE3b (spec_teacher_v1 rev 5 §15.1a, owner decision 5): every lesson delayed check committed by a receipt written by ``at`` and not yet answered as of ``at`` (no attempt on its item after the lesson closed, known at or before ``at``: the availability predicate, a decision…
- `episode_tables_present(connection: sqlite3.Connection) -> bool` ([source](../../../../../../../src/learnloop/db/stores/lessons.py), line 361)
- `insert_episode(connection: sqlite3.Connection, row: Mapping[str, Any]) -> bool` ([source](../../../../../../../src/learnloop/db/stores/lessons.py), line 367) — One episode at its opening; False when its opening action already has one (a recovered action).
- `close_episode(connection: sqlite3.Connection, episode_id: str, fields: Mapping[str, Any]) -> bool` ([source](../../../../../../../src/learnloop/db/stores/lessons.py), line 381) — Set an open episode's closing fields once; False when it was already closed.
- `episodes(connection: sqlite3.Connection, lesson_id: str | None=None) -> list[dict[str, Any]]` ([source](../../../../../../../src/learnloop/db/stores/lessons.py), line 393)
- `insert_interval(connection: sqlite3.Connection, row: Mapping[str, Any]) -> bool` ([source](../../../../../../../src/learnloop/db/stores/lessons.py), line 405) — One activity interval; False when its (lesson, screen session, seq) is already recorded (a resend).
- `intervals(connection: sqlite3.Connection, lesson_id: str | None=None) -> list[dict[str, Any]]` ([source](../../../../../../../src/learnloop/db/stores/lessons.py), line 417)
- `delayed_present(connection: sqlite3.Connection) -> bool` ([source](../../../../../../../src/learnloop/db/stores/lessons.py), line 433)
- `insert_delayed_event(connection: sqlite3.Connection, row: Mapping[str, Any]) -> bool` ([source](../../../../../../../src/learnloop/db/stores/lessons.py), line 438) — One event of a check, at most once per kind (the table's UNIQUE key): a retried write is a no-op, False.
- `delayed_events(connection: sqlite3.Connection, *, lesson_id: str | None=None, item_id: str | None=None, until: str | None=None) -> list[dict[str, Any]]` ([source](../../../../../../../src/learnloop/db/stores/lessons.py), line 448) — Events in the order they were written (``created_at``, then id), with ``detail`` parsed; [] before 279.

### Module constants

- `FROM_PARTIAL` ([src/learnloop/db/stores/lessons.py](../../../../../../../src/learnloop/db/stores/lessons.py), line 179)
- `SCREEN_PASSED` ([src/learnloop/db/stores/lessons.py](../../../../../../../src/learnloop/db/stores/lessons.py), line 232)
- `EPISODE_OPEN_COLUMNS` ([src/learnloop/db/stores/lessons.py](../../../../../../../src/learnloop/db/stores/lessons.py), line 343)
- `EPISODE_CLOSE_COLUMNS` ([src/learnloop/db/stores/lessons.py](../../../../../../../src/learnloop/db/stores/lessons.py), line 352)
- `DELAYED_COLUMNS` ([src/learnloop/db/stores/lessons.py](../../../../../../../src/learnloop/db/stores/lessons.py), line 427)

### Explicit exports

`__all__` declares:

- `DELAYED_COLUMNS`
- `delayed_events`
- `delayed_present`
- `insert_delayed_event`
- `EPISODE_CLOSE_COLUMNS`
- `EPISODE_OPEN_COLUMNS`
- `append_turn`
- `checks`
- `close_episode`
- `close_lesson`
- `episode_tables_present`
- `episodes`
- `insert_episode`
- `insert_interval`
- `intervals`
- `insert_check`
- `insert_lesson`
- `insert_plan`
- `insert_receipt`
- `lesson`
- `lessons_on`
- `pending_delayed_checks`
- `payload_hash`
- `plans`
- `receipt`
- `turns`

## Internal implementation anchors

- `_dumps(value: Any) -> str` ([source](../../../../../../../src/learnloop/db/stores/lessons.py), line 22)
- `_row(cursor: sqlite3.Cursor, row: Sequence[Any]) -> dict[str, Any]` ([source](../../../../../../../src/learnloop/db/stores/lessons.py), line 26)
- `_generated_ready(connection: sqlite3.Connection, lesson_id: str, entry: Mapping[str, Any], at: str) -> dict[str, Any]` ([source](../../../../../../../src/learnloop/db/stores/lessons.py), line 323) — A generated check's question, commitment and date when it is ready by ``at`` and not missing or exposed by then; else no question (so it is not pending).

## Who imports or calls it

> [!note] Static evidence boundary
> “Calls” below means a direct call through a statically imported name that the AST can resolve. Registry, entry-point, reflection, and string-based dispatch can add runtime consumers.

- [[Reference/Modules/learnloop/attempts/cold_outcomes|learnloop.attempts.cold_outcomes]] — imports `module`; statically calls `delayed_events`
- [[Reference/Modules/learnloop/attempts/delayed_check_exposure|learnloop.attempts.delayed_check_exposure]] — imports `module`; statically calls `delayed_events`, `insert_delayed_event`
- [[Reference/Modules/learnloop/daily_plan/check_delivery|learnloop.daily_plan.check_delivery]] — imports `receipt_check_entries`; statically calls `receipt_check_entries`
- [[Reference/Modules/learnloop/daily_plan/objective_inputs|learnloop.daily_plan.objective_inputs]] — imports `module`; statically calls `pending_delayed_checks`
- [[Reference/Modules/learnloop/db/lesson_replies|learnloop.db.lesson_replies]] — imports `module`; statically calls `lesson`, `turns`
- [[Reference/Modules/learnloop/delayed_checks|learnloop.delayed_checks]] — imports `pending_delayed_checks`; statically calls `pending_delayed_checks`
- [[Reference/Modules/learnloop/diagnosis/text_gaps/sources|learnloop.diagnosis.text_gaps.sources]] — imports `module`; statically calls `lesson`, `turns`
- [[Reference/Modules/learnloop/scheduling/lesson_delayed|learnloop.scheduling.lesson_delayed]] — imports `module`; statically calls `delayed_events`, `insert_delayed_event`
- [[Reference/Modules/learnloop/scheduling/lesson_delayed_serve|learnloop.scheduling.lesson_delayed_serve]] — imports `module`; statically calls `latest_passing_screen`, `lesson`, `partial_retention_dues`, `receipt`
- [[Reference/Modules/learnloop/teacher/actions|learnloop.teacher.actions]] — imports `module`; statically calls `receipt`
- [[Reference/Modules/learnloop/teacher/brief|learnloop.teacher.brief]] — imports `delayed_events`, `module`; statically calls `checks`, `delayed_events`, `lessons_on`, `receipt`, `turns`
- [[Reference/Modules/learnloop/teacher/checks|learnloop.teacher.checks]] — imports `module`; statically calls `insert_check`
- [[Reference/Modules/learnloop/teacher/compaction|learnloop.teacher.compaction]] — imports `module`; statically calls `checks`, `episode_tables_present`, `episodes`
- [[Reference/Modules/learnloop/teacher/delayed_drain|learnloop.teacher.delayed_drain]] — imports `module`; statically calls `latest_passing_screen`, `partial_retention_dues`
- [[Reference/Modules/learnloop/teacher/delayed_generated|learnloop.teacher.delayed_generated]] — imports `module`; statically calls `insert_delayed_screen`, `lesson`, `partial_receipts`, `receipt`
- [[Reference/Modules/learnloop/teacher/displays|learnloop.teacher.displays]] — imports `module`; statically calls `lesson`, `turns`
- [[Reference/Modules/learnloop/teacher/episodes|learnloop.teacher.episodes]] — imports `module`; statically calls `close_episode`, `episode_tables_present`, `episodes`, `insert_episode`, `insert_interval`, `intervals`, `lesson`, `turns`
- [[Reference/Modules/learnloop/teacher/intake|learnloop.teacher.intake]] — imports `module`; statically calls `lesson`
- [[Reference/Modules/learnloop/teacher/probes|learnloop.teacher.probes]] — imports `module`; statically calls `append_turn`, `lesson`, `turns`
- [[Reference/Modules/learnloop/teacher/report|learnloop.teacher.report]] — imports `module`; statically calls `episode_tables_present`, `episodes`, `receipt`
- [[Reference/Modules/learnloop/teacher/service|learnloop.teacher.service]] — imports `module`; statically calls `append_turn`, `checks`, `close_lesson`, `episode_tables_present`, `episodes`, `insert_lesson`, `insert_partial_receipt`, `insert_plan`, `insert_receipt`, `lesson`, `next_seq`, `partial_receipts`, `plans`, `turns`
- [[Reference/Modules/learnloop/teacher/summaries|learnloop.teacher.summaries]] — imports `module`; statically calls `lesson`
- [[Reference/Modules/learnloop/teacher/te2|learnloop.teacher.te2]] — imports `module`; statically calls `lessons_on`, `plans`

## Dependencies

### LearnLoop dependencies

- [[Reference/Modules/learnloop/db/attempt_availability|learnloop.db.attempt_availability]] — imports `attempt_time_sql`; calls `attempt_time_sql`
- [[Reference/Modules/learnloop/db/evidence_order|learnloop.db.evidence_order]] — imports `module`; calls `hide`
- [[Reference/Modules/learnloop/ids|learnloop.ids]] — imports `new_ulid`; calls `new_ulid`

### Platform and third-party dependencies

- Standard library: `__future__`, `collections`, `hashlib`, `json`, `sqlite3`, `typing`
- Third party: none imported directly

## Larger workflow participation

Use this module in context through:

- [[Inspect Persistent State]]
- [[Doctor Migrations and Recovery]]

Static participation evidence comes from [[Reference/Modules/learnloop/attempts/cold_outcomes|learnloop.attempts.cold_outcomes]], [[Reference/Modules/learnloop/attempts/delayed_check_exposure|learnloop.attempts.delayed_check_exposure]], [[Reference/Modules/learnloop/daily_plan/check_delivery|learnloop.daily_plan.check_delivery]], [[Reference/Modules/learnloop/daily_plan/objective_inputs|learnloop.daily_plan.objective_inputs]], [[Reference/Modules/learnloop/db/lesson_replies|learnloop.db.lesson_replies]] and 18 more.

The workflow notes own end-to-end sequencing; this reference owns only the module-level source map, contracts, and change surface.

## Tests that define behavior

- [tests/lesson_replies_helpers.py](../../../../../../../tests/lesson_replies_helpers.py) — direct import
- [tests/lesson_steps_ls3_helpers.py](../../../../../../../tests/lesson_steps_ls3_helpers.py) — direct import
- [tests/lesson_steps_ls4_helpers.py](../../../../../../../tests/lesson_steps_ls4_helpers.py) — direct import
- [tests/protection_matrix_helpers.py](../../../../../../../tests/protection_matrix_helpers.py) — direct import
- [tests/teacher_te2_probes_helpers.py](../../../../../../../tests/teacher_te2_probes_helpers.py) — direct import
- [tests/teacher_te2log_receipt_helpers.py](../../../../../../../tests/teacher_te2log_receipt_helpers.py) — direct import
- [tests/teacher_te8a_helpers.py](../../../../../../../tests/teacher_te8a_helpers.py) — direct import
- [tests/test_check_end_records.py](../../../../../../../tests/test_check_end_records.py) — direct import
  - `test_retaught_checks_are_read_up_to_the_cap_with_their_count`
- [tests/test_ih7_lesson_sources_follow_diagnosis.py](../../../../../../../tests/test_ih7_lesson_sources_follow_diagnosis.py) — direct import
- [tests/test_lesson_answer_turns.py](../../../../../../../tests/test_lesson_answer_turns.py) — direct import
  - `test_a_retry_of_a_stranded_check_answer_turn_appends_no_second`
- [tests/test_lesson_close_keeps_saved_answer.py](../../../../../../../tests/test_lesson_close_keeps_saved_answer.py) — direct import
- [tests/test_lesson_delayed_sealed_census.py](../../../../../../../tests/test_lesson_delayed_sealed_census.py) — direct import
  - `test_the_open_names_return_no_word_of_the_question`
- [tests/test_lesson_grade_forecast.py](../../../../../../../tests/test_lesson_grade_forecast.py) — direct import
  - `test_withdrawal_during_preparation_discards_the_losing_grade`
- [tests/test_lesson_partial_receipts_migration.py](../../../../../../../tests/test_lesson_partial_receipts_migration.py) — direct import
  - `test_a_partial_receipt_is_append_only_and_one_per_turn`
  - `test_a_screen_at_serve_is_append_only_one_per_turn_and_the_latest_pass_is_read`
- [tests/test_lesson_replies.py](../../../../../../../tests/test_lesson_replies.py) — direct import
  - `test_an_older_lesson_is_judged_through_its_accepted_turns_capabilities`
- [tests/test_lesson_reply_priming.py](../../../../../../../tests/test_lesson_reply_priming.py) — direct import
  - `test_a_refusal_on_a_reply_the_learner_had_opened_keeps_todays_words`
  - `test_another_lessons_unopened_check_on_the_topic_decides_a_retaught_exposure`
  - `test_rows_arriving_during_grading_never_change_what_the_door_recorded`
- [tests/test_lesson_reply_report.py](../../../../../../../tests/test_lesson_reply_report.py) — direct import
  - `test_re_teaching_by_another_lessons_unopened_check_is_attributed_from_its_check_ids`
- [tests/test_lesson_steps_ls1.py](../../../../../../../tests/test_lesson_steps_ls1.py) — direct import
  - `test_ls1_3_a_close_by_another_process_during_the_recap_is_not_closed_twice`
  - `test_ls1_3_a_partial_receipt_committed_during_the_recap_is_not_committed_again`
  - `test_ls1_3_a_question_made_ready_during_the_recap_is_retired_once`
  - `test_ls1_3_an_answer_saved_by_another_process_during_the_recap_is_kept_unassessed`
  - `test_ls1_4_a_busy_usage_append_raises_the_teachers_failure`
- [tests/test_lesson_steps_ls2.py](../../../../../../../tests/test_lesson_steps_ls2.py) — direct import
  - `test_ls2_4_a_probe_generated_while_a_step_runs_commits_after_the_step_once`
  - `test_ls2_7_a_probe_stranded_while_the_lock_was_unavailable_is_refused_once_the_lock_is_back`
- [tests/test_lesson_steps_ls2_census.py](../../../../../../../tests/test_lesson_steps_ls2_census.py) — direct import
  - `test_ls2_8_every_lesson_write_happens_while_the_lesson_lock_is_held`
  - `test_ls2_8_every_outbox_write_of_probe_answers_teach_anyway_and_topic_commands_holds_the_lock`
- [tests/test_lesson_steps_ls3_bindings.py](../../../../../../../tests/test_lesson_steps_ls3_bindings.py) — direct import
  - `test_a_probe_answer_with_another_confidence_is_returned`
  - `test_a_protection_close_keeps_a_saved_probe_answer_with_no_attempt_grade_or_evidence`
- [tests/test_lesson_steps_ls3_table.py](../../../../../../../tests/test_lesson_steps_ls3_table.py) — direct import
- [tests/test_lesson_steps_ls4_faults.py](../../../../../../../tests/test_lesson_steps_ls4_faults.py) — direct import
- [tests/test_lesson_steps_ls6a_debts.py](../../../../../../../tests/test_lesson_steps_ls6a_debts.py) — direct import
  - `test_every_partial_receipt_is_written_while_the_lesson_lock_is_held`
- [tests/test_lesson_steps_ls6a_edges.py](../../../../../../../tests/test_lesson_steps_ls6a_edges.py) — direct import
  - `test_another_lessons_check_on_the_learning_object_is_the_re_teaching_it_names`
- [tests/test_lesson_steps_ls6b_order.py](../../../../../../../tests/test_lesson_steps_ls6b_order.py) — direct import
- [tests/test_reveal_verdict_knowledge.py](../../../../../../../tests/test_reveal_verdict_knowledge.py) — direct import
- [tests/test_te3a_lesson_opportunity.py](../../../../../../../tests/test_te3a_lesson_opportunity.py) — direct import
  - `test_landing_r1_a_probe_lesson_freezes_every_display_and_its_receipt_is_judged_not_failed_closed`
- [tests/test_te3b_population.py](../../../../../../../tests/test_te3b_population.py) — direct import
  - `test_the_population_holds_los_with_a_pending_lesson_check`
- [tests/test_teacher_te2_probes.py](../../../../../../../tests/test_teacher_te2_probes.py) — direct import
  - `test_a_reserved_question_match_gives_no_probe`
- [tests/test_teacher_te2_review_fixes.py](../../../../../../../tests/test_teacher_te2_review_fixes.py) — direct import
  - `test_f3_a_fault_after_the_attempt_rolls_everything_back_and_the_answer_can_be_sent_again`
- [tests/test_teacher_te2log_activity.py](../../../../../../../tests/test_teacher_te2log_activity.py) — direct import
  - `test_a_bad_interval_is_refused_alone`
- [tests/test_teacher_te2log_episodes.py](../../../../../../../tests/test_teacher_te2log_episodes.py) — direct import
  - `test_a_refused_episode_row_rolls_back_alone_and_never_blocks_the_turn`
  - `test_te1s_forecast_node_is_resolved_and_guarded_with_the_switch_off`
- [tests/test_teacher_te5_compaction.py](../../../../../../../tests/test_teacher_te5_compaction.py) — direct import
  - `test_compacted_correction_records_one_boundary`
  - `test_interrupted_compaction_preserves_evidence_and_replays_receipt`
  - `test_last_turn_plan_in_receipt_matches_stored_versions`
  - `test_live_boundary_and_predecessor_bytes`
- [tests/test_teacher_te5_review_evidence.py](../../../../../../../tests/test_teacher_te5_review_evidence.py) — direct import
  - `test_teaching_on_an_itemless_topic_makes_a_generated_probe_on_it_dependent`
- [tests/test_teacher_te5_review_recovery.py](../../../../../../../tests/test_teacher_te5_review_recovery.py) — direct import
- [tests/test_teacher_te6_coldness.py](../../../../../../../tests/test_teacher_te6_coldness.py) — direct import
- [tests/test_teacher_te6_delayed_evidence.py](../../../../../../../tests/test_teacher_te6_delayed_evidence.py) — direct import
  - `test_the_routers_population_sees_a_generated_check_once_it_is_ready`
- [tests/test_teacher_te8a_boundaries.py](../../../../../../../tests/test_teacher_te8a_boundaries.py) — direct import
  - `test_a_receipt_while_the_learner_is_still_in_the_lesson_is_harmless`
- [tests/test_teacher_te8a_open_lessons.py](../../../../../../../tests/test_teacher_te8a_open_lessons.py) — direct import
  - `test_a_write_that_fails_never_fails_its_boundary_and_the_next_boundary_writes_it`
  - `test_below_the_tag_an_open_lesson_writes_nothing_and_is_only_left_out`
  - `test_resuming_and_finishing_commits_each_node_once_and_the_close_relists_the_partial_ones`
  - `test_the_receipt_at_the_tag_without_a_boundary_is_the_predecessors_shape`
- [tests/test_teacher_te8a_serve_screen.py](../../../../../../../tests/test_teacher_te8a_serve_screen.py) — direct import
  - `test_a_probe_whose_premise_gives_the_answer_exposes_the_check_answered_or_retired_unanswered`
  - `test_a_served_probes_recorded_question_never_stands_in_for_its_solution_and_lineage`
  - `test_feedback_on_an_inline_check_that_states_the_answer_exposes_the_delayed_check`
  - `test_inline_feedback_that_gives_a_committed_vault_items_answer_makes_its_answer_not_cold`
  - `test_probe_feedback_that_gives_a_committed_vault_items_answer_makes_its_answer_not_cold`

## Modification guidance

- Change persistence mechanics or the owning table-family API here. Schema changes must include a migration, an explicit table role, and rebuild/compatibility review.
- Run the directly importing tests below, then the architecture/import-linter checks when imports or public ownership change.
- Treat `__all__` as an intentional compatibility surface and update consumers and documentation when it changes.

### Regeneration and review checklist

1. Modify [src/learnloop/db/stores/lessons.py](../../../../../../../src/learnloop/db/stores/lessons.py) and its owning tests.
2. Regenerate [[Module Catalog]] so imports, symbols, source provenance, and test anchors remain current.
3. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_validate.py`.
4. If ownership or workflow behavior changed, update the linked canonical concept or workflow note—not a duplicate explanation here.
