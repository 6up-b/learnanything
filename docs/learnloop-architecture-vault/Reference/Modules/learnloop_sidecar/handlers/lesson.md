---
title: "learnloop_sidecar.handlers.lesson"
type: "module-reference"
status: "current"
refactor_status: "ACTIVE"
version: "1.0.0"
source_path: "src/learnloop_sidecar/handlers/lesson.py"
source_paths:
  - "src/learnloop_sidecar/handlers/lesson.py"
generated: true
generated_at: "2026-11-02"
package: "learnloop_sidecar.handlers"
layer: "adapter"
concepts:
  - "Architecture Overview"
workflows:
  - "Initialize a Vault"
  - "Start a Learning Cycle"
  - "Import Canonical Sources"
  - "Process Model Output"
  - "Inspect Persistent State"
aliases:
  - "learnloop_sidecar.handlers.lesson module"
  - "src/learnloop_sidecar/handlers/lesson.py"
tags:
  - "docs/module"
  - "architecture/reference"
  - "refactor/active"
  - "layer/adapter"
  - "package/learnloop-sidecar-handlers"
---

# `learnloop_sidecar.handlers.lesson`

> [!info] Generated source reference
> Facts in this note are generated from the Python AST and repository tests, at the commit in [[Reference/_generated|Generated Reference Provenance]]. Purpose and change guidance are conservative inferences from those facts. Regenerate with `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_generate.py`; do not hand-edit generated sections.

Up: [[Reference/Modules/learnloop_sidecar/handlers/_package|learnloop_sidecar.handlers]] · Root: [[Module Catalog]] · Jump to [[#Public API|API]], [[#Who imports or calls it|callers]], [[#Tests that define behavior|tests]], or [[#Modification guidance|change guidance]].

## Why this module exists

`learnloop_sidecar.handlers.lesson` exists within [[Reference/Modules/learnloop_sidecar/handlers/_package|learnloop_sidecar.handlers]] to own the behavior summarized by its module contract: Teacher TE1 RPCs: a lesson (spec_teacher_v1 §6, §17, §19).

The authoritative system-level explanation remains in [[Architecture Overview]]; this note records where this source module participates rather than restating those concepts.

^module-purpose

## Source facts

| Fact | Value |
|---|---|
| Source | [src/learnloop_sidecar/handlers/lesson.py](../../../../../../src/learnloop_sidecar/handlers/lesson.py) |
| Source lines | 661 |
| Owning package | [[Reference/Modules/learnloop_sidecar/handlers/_package|learnloop_sidecar.handlers]] |
| Architecture layer | `adapter` |
| Refactor status | `ACTIVE` |

## Public API

- `class LessonSelection(ParamsModel)` ([source](../../../../../../src/learnloop_sidecar/handlers/lesson.py), line 103)
- `class LessonTurnInput(ParamsModel)` ([source](../../../../../../src/learnloop_sidecar/handlers/lesson.py), line 109)
- `class LessonStepInput(LessonTurnInput)` ([source](../../../../../../src/learnloop_sidecar/handlers/lesson.py), line 139) — ``lesson.turn``'s input and the client's own id for the step: the same id again answers the same step.
- `class LessonStepJobInput(ParamsModel)` ([source](../../../../../../src/learnloop_sidecar/handlers/lesson.py), line 145)
- `class LessonViewInput(ParamsModel)` ([source](../../../../../../src/learnloop_sidecar/handlers/lesson.py), line 149)
- `class LessonGoalInput(ParamsModel)` ([source](../../../../../../src/learnloop_sidecar/handlers/lesson.py), line 155) — TE2 (§11.5): the typed goal to resolve (C0b's resolver; no lesson is written).
- `class LessonOpenLessonsInput(ParamsModel)` ([source](../../../../../../src/learnloop_sidecar/handlers/lesson.py), line 161)
- `class LessonListInput(ParamsModel)` ([source](../../../../../../src/learnloop_sidecar/handlers/lesson.py), line 165) — RD9a (spec §11.1, §12.5): the lessons named, or those on any of the LOs named, or all of them.
- `class LessonActivityInterval(ParamsModel)` ([source](../../../../../../src/learnloop_sidecar/handlers/lesson.py), line 172) — One interval of the lesson screen (TE2-log, spec §11.6): on the client's clock, foreground with input or not.
- `class LessonActivityInput(ParamsModel)` ([source](../../../../../../src/learnloop_sidecar/handlers/lesson.py), line 182)
- `route_unavailable_message(label: str, *, saved: bool) -> str` ([source](../../../../../../src/learnloop_sidecar/handlers/lesson.py), line 196) — The unavailable route's line, true to what exists (followups batch 5, C: an opening that failed before its lesson was saved said "your lesson is saved").
- `class LessonSuggestionInput(ParamsModel)` ([source](../../../../../../src/learnloop_sidecar/handlers/lesson.py), line 205)
- `class LessonSuggestionRespondInput(ParamsModel)` ([source](../../../../../../src/learnloop_sidecar/handlers/lesson.py), line 209)
- `lesson_turn(ctx: SidecarContext, params: LessonTurnInput) -> dict[str, Any]` ([source](../../../../../../src/learnloop_sidecar/handlers/lesson.py), line 267) — One step of a lesson; see the module docstring.
- `lesson_step(ctx: SidecarContext, params: LessonStepInput) -> dict[str, Any]` ([source](../../../../../../src/learnloop_sidecar/handlers/lesson.py), line 416) — ``lesson.turn``'s work as a polled job (see the module docstring): refusals that need no model come back at once; the step's model calls run on a thread the context owns, so the sidecar answers other requests meanwhile.
- `lesson_step_job(ctx: SidecarContext, params: LessonStepJobInput) -> dict[str, Any]` ([source](../../../../../../src/learnloop_sidecar/handlers/lesson.py), line 511) — A step's state, at once (never waits).
- `lesson_step_cancel(ctx: SidecarContext, params: LessonStepJobInput) -> dict[str, Any]` ([source](../../../../../../src/learnloop_sidecar/handlers/lesson.py), line 518) — Stop waiting for a step: its next model request is refused before it is sent; one already sent finishes and its turn is recorded.
- `lesson_view(ctx: SidecarContext, params: LessonViewInput) -> dict[str, Any]` ([source](../../../../../../src/learnloop_sidecar/handlers/lesson.py), line 529) — The lesson as the screen shows it (no model call).
- `lesson_goal(ctx: SidecarContext, params: LessonGoalInput) -> dict[str, Any]` ([source](../../../../../../src/learnloop_sidecar/handlers/lesson.py), line 549) — Teacher TE2 (§11.5): a typed goal resolved by C0b's resolver (one plan call; none when the same words over the same topics were resolved before): the topics it needs, each with the phrase it answers, and what nothing matched with a proposed topic.
- `lesson_open_lessons(ctx: SidecarContext, params: LessonOpenLessonsInput) -> dict[str, Any]` ([source](../../../../../../src/learnloop_sidecar/handlers/lesson.py), line 567) — Teacher TE2 (§11.8): Today's *Continue your lesson on X* (no model call; empty unless TE2 serves).
- `lesson_list(ctx: SidecarContext, params: LessonListInput) -> dict[str, Any]` ([source](../../../../../../src/learnloop_sidecar/handlers/lesson.py), line 591) — Reader workbench RD9a: lesson summaries for the lesson windows' tabs, the path view and the Lessons place (no model call, nothing written), each with where it is and its additions pad when one exists.
- `lesson_activity(ctx: SidecarContext, params: LessonActivityInput) -> dict[str, Any]` ([source](../../../../../../src/learnloop_sidecar/handlers/lesson.py), line 618) — Teacher TE2-log (spec §11.6): append the lesson screen's activity intervals (no model call, never evidence, never a decision).
- `lesson_suggestion(ctx: SidecarContext, params: LessonSuggestionInput) -> dict[str, Any]` ([source](../../../../../../src/learnloop_sidecar/handlers/lesson.py), line 636) — Today's suggestion card, or ``null`` (TE1b; no model call).
- `lesson_suggestion_respond(ctx: SidecarContext, params: LessonSuggestionRespondInput) -> dict[str, Any]` ([source](../../../../../../src/learnloop_sidecar/handlers/lesson.py), line 646) — The learner's one response to the card (TE1b); a Start returns the lesson to open.

### Module constants

- `LESSON_RPCS` ([src/learnloop_sidecar/handlers/lesson.py](../../../../../../src/learnloop_sidecar/handlers/lesson.py), line 82)
- `LESSON_ACTIVITY_RPCS` ([src/learnloop_sidecar/handlers/lesson.py](../../../../../../src/learnloop_sidecar/handlers/lesson.py), line 85)
- `LESSON_TE2_RPCS` ([src/learnloop_sidecar/handlers/lesson.py](../../../../../../src/learnloop_sidecar/handlers/lesson.py), line 88)
- `LESSON_WINDOW_RPCS` ([src/learnloop_sidecar/handlers/lesson.py](../../../../../../src/learnloop_sidecar/handlers/lesson.py), line 91)
- `LESSON_STEP_RPCS` ([src/learnloop_sidecar/handlers/lesson.py](../../../../../../src/learnloop_sidecar/handlers/lesson.py), line 93)
- `STEP_KIND` ([src/learnloop_sidecar/handlers/lesson.py](../../../../../../src/learnloop_sidecar/handlers/lesson.py), line 94)
- `_STEP_REGISTRY` ([src/learnloop_sidecar/handlers/lesson.py](../../../../../../src/learnloop_sidecar/handlers/lesson.py), line 95)
- `MAX_RUNNING_STEPS` ([src/learnloop_sidecar/handlers/lesson.py](../../../../../../src/learnloop_sidecar/handlers/lesson.py), line 97)
- `LESSON_BUSY_MESSAGE` ([src/learnloop_sidecar/handlers/lesson.py](../../../../../../src/learnloop_sidecar/handlers/lesson.py), line 98)
- `STEP_NOT_FOUND_MESSAGE` ([src/learnloop_sidecar/handlers/lesson.py](../../../../../../src/learnloop_sidecar/handlers/lesson.py), line 99)

## Internal implementation anchors

- `class _RouteUnavailable(SidecarError)` ([source](../../../../../../src/learnloop_sidecar/handlers/lesson.py), line 190) — The teacher's route is not ready; :func:`lesson_turn` words it by whether the lesson exists yet.
- `_error(exc: S.LessonError) -> SidecarError` ([source](../../../../../../src/learnloop_sidecar/handlers/lesson.py), line 217)
- `_figure_builder(ctx: SidecarContext, vault: Any, repository: Any) -> Any` ([source](../../../../../../src/learnloop_sidecar/handlers/lesson.py), line 223) — Reader RW5d P4b: how a lesson builds its teacher's visual (inline: the turn waits on it).
- `_clients(ctx: SidecarContext, vault: Any) -> S.Clients` ([source](../../../../../../src/learnloop_sidecar/handlers/lesson.py), line 239)
- `_refuse_while_check_open(repository: Any, params: LessonTurnInput) -> None` ([source](../../../../../../src/learnloop_sidecar/handlers/lesson.py), line 277)
- `_turn(ctx: SidecarContext, vault: Any, repository: Any, params: LessonTurnInput) -> dict[str, Any]` ([source](../../../../../../src/learnloop_sidecar/handlers/lesson.py), line 286) — The step's work (the teacher's and the grader's calls): on the request for ``lesson.turn``, on a thread the context owns for ``lesson.step``.
- `_after_turn(ctx: SidecarContext, params: LessonTurnInput, result: dict[str, Any]) -> None` ([source](../../../../../../src/learnloop_sidecar/handlers/lesson.py), line 345) — What a finished step asks of the context (a reload, the worker, figure prefetch): on the request loop only.
- `_steps(ctx: SidecarContext) -> PJ.PolledJobs` ([source](../../../../../../src/learnloop_sidecar/handlers/lesson.py), line 369)
- `_step_payload(ctx: SidecarContext, known: PJ.PolledJob | PJ.Receipt) -> dict[str, Any]` ([source](../../../../../../src/learnloop_sidecar/handlers/lesson.py), line 373)
- `_known_step(ctx: SidecarContext, request_id: str) -> PJ.PolledJob | PJ.Receipt` ([source](../../../../../../src/learnloop_sidecar/handlers/lesson.py), line 502)
- `_protected(vault: Any, repository: Any, lessons: list[dict[str, Any]]) -> list[dict[str, Any]]` ([source](../../../../../../src/learnloop_sidecar/handlers/lesson.py), line 580) — The lessons as the goal lens's protection lets them be named now (D15).

## Who imports or calls it

> [!note] Static evidence boundary
> “Calls” below means a direct call through a statically imported name that the AST can resolve. Registry, entry-point, reflection, and string-based dispatch can add runtime consumers.

- [[Reference/Modules/learnloop_sidecar/handlers/__init__|learnloop_sidecar.handlers]] — imports `module`

## Dependencies

### LearnLoop dependencies

- [[Reference/Modules/learnloop/ai/plan_fallback|learnloop.ai.plan_fallback]] — imports `module`; calls `relay_job_offer`
- [[Reference/Modules/learnloop/ai/routing|learnloop.ai.routing]] — imports `ready_client_for_task`; calls `ready_client_for_task`
- [[Reference/Modules/learnloop/clock|learnloop.clock]] — imports `utc_now_iso`; calls `utc_now_iso`
- [[Reference/Modules/learnloop/curriculum/goal_lens|learnloop.curriculum.goal_lens]] — imports `module`; calls `protect_lessons`
- [[Reference/Modules/learnloop/daily_plan/lesson_suggestion|learnloop.daily_plan.lesson_suggestion]] — imports `SuggestionError`, `respond`, `today_suggestion`; calls `respond`, `today_suggestion`
- [[Reference/Modules/learnloop/db/stores/pad_reads|learnloop.db.stores.pad_reads]] — imports `module`; calls `lesson_additions_pads`
- [[Reference/Modules/learnloop/figures/build|learnloop.figures.build]] — imports `module`; calls `build_figure`
- [[Reference/Modules/learnloop/ids|learnloop.ids]] — imports `new_ulid`; calls `new_ulid`
- [[Reference/Modules/learnloop/notebook_runtime/lessons|learnloop.notebook_runtime.lessons]] — imports `lesson_notebook_path`; calls `lesson_notebook_path`
- [[Reference/Modules/learnloop/teacher/brief|learnloop.teacher.brief]] — imports `PROTECTED_SELECTION`
- [[Reference/Modules/learnloop/teacher/episodes|learnloop.teacher.episodes]] — imports `module`; calls `record_intervals`
- [[Reference/Modules/learnloop/teacher/probes|learnloop.teacher.probes]] — imports `module`; calls `held_serving`
- [[Reference/Modules/learnloop/teacher/service|learnloop.teacher.service]] — imports `module`; calls `Clients`, `StepControl`, `keep_step_input`, `lessons_active`, `open_lesson`, `open_lessons`, `require_active`, `retry_kind`, `step_control`, `take_turn`, `view_lesson`, `whereabouts`
- [[Reference/Modules/learnloop/teacher/summaries|learnloop.teacher.summaries]] — imports `lesson_summaries`; calls `lesson_summaries`
- [[Reference/Modules/learnloop/teacher/topics|learnloop.teacher.topics]] — imports `module`; calls `resolve`
- [[Reference/Modules/learnloop/teacher/worker|learnloop.teacher.worker]] — imports `module`; calls `reserve`, `working_on`
- [[Reference/Modules/learnloop_sidecar/check_hold|learnloop_sidecar.check_hold]] — imports `refuse_while_check_open`; calls `refuse_while_check_open`
- [[Reference/Modules/learnloop_sidecar/context|learnloop_sidecar.context]] — imports `SidecarContext`
- [[Reference/Modules/learnloop_sidecar/dto|learnloop_sidecar.dto]] — imports `ParamsModel`, `versioned`; calls `versioned`
- [[Reference/Modules/learnloop_sidecar/errors|learnloop_sidecar.errors]] — imports `SidecarError`; calls `SidecarError`
- [[Reference/Modules/learnloop_sidecar/handlers/ai_providers|learnloop_sidecar.handlers.ai_providers]] — imports `MANUAL_PROVIDER`, `grading_source_for_provider`, `provider_label`, `ready_grading_provider`; calls `grading_source_for_provider`, `provider_label`, `ready_grading_provider`
- [[Reference/Modules/learnloop_sidecar/handlers/goal_lens|learnloop_sidecar.handlers.goal_lens]] — imports `protection_now`; calls `protection_now`
- [[Reference/Modules/learnloop_sidecar/handlers/sessions|learnloop_sidecar.handlers.sessions]] — imports `refuse_moved_session`; calls `refuse_moved_session`
- [[Reference/Modules/learnloop_sidecar/polled_jobs|learnloop_sidecar.polled_jobs]] — imports `module`; calls `registry`, `vault_key`
- [[Reference/Modules/learnloop_sidecar/prefetch_runtime|learnloop_sidecar.prefetch_runtime]] — imports `notify`; calls `notify`
- [[Reference/Modules/learnloop_sidecar/registry|learnloop_sidecar.registry]] — imports `method`; calls `method`
- [[Reference/Modules/learnloop_sidecar/workbench_protection|learnloop_sidecar.workbench_protection]] — imports `block_places`, `reading_places`, `refuse_protected`; calls `block_places`, `reading_places`, `refuse_protected`

### Platform and third-party dependencies

- Standard library: `__future__`, `contextlib`, `dataclasses`, `pathlib`, `typing`
- Third party: `pydantic`

## Larger workflow participation

Use this module in context through:

- [[Initialize a Vault]]
- [[Start a Learning Cycle]]
- [[Import Canonical Sources]]
- [[Process Model Output]]
- [[Inspect Persistent State]]

Static participation evidence comes from [[Reference/Modules/learnloop_sidecar/handlers/__init__|learnloop_sidecar.handlers]].

The workflow notes own end-to-end sequencing; this reference owns only the module-level source map, contracts, and change surface.

## Tests that define behavior

- [tests/lesson_step_helpers.py](../../../../../../tests/lesson_step_helpers.py) — direct import
- [tests/test_followups_batch5_lesson.py](../../../../../../tests/test_followups_batch5_lesson.py) — direct import
  - `test_c_a_step_of_a_saved_lesson_whose_route_is_down_says_it_is_saved`
  - `test_c_an_opening_whose_route_is_down_says_nothing_was_saved`
  - `test_c_an_opening_whose_teacher_call_fails_after_the_save_says_it_is_saved_and_carries_its_id`
- [tests/test_followups_batch6_verify_fixes.py](../../../../../../tests/test_followups_batch6_verify_fixes.py) — direct import
  - `test_v2_a_lessons_turn_carries_learner_activity`
- [tests/test_ih7_lesson_sources_follow_diagnosis.py](../../../../../../tests/test_ih7_lesson_sources_follow_diagnosis.py) — direct import
  - `test_the_sidecar_passes_the_learn_this_preference_to_the_opening`
- [tests/test_lesson_list_positions.py](../../../../../../tests/test_lesson_list_positions.py) — direct import
  - `test_a_finished_lesson_lists_its_later_checks_as_its_close_card_reads_them`
  - `test_a_held_row_keeps_its_neutral_title_with_the_new_fields`
  - `test_a_lesson_before_its_plan_has_no_step`
  - `test_a_lesson_on_a_topic_a_begun_check_covers_names_nothing_on_the_phone_or_the_lessons_off_list`
  - `test_an_open_lesson_says_its_step_and_last_use`
  - `test_the_phone_gets_only_the_title_of_a_lesson_nothing_holds`
- [tests/test_lesson_one_worker.py](../../../../../../tests/test_lesson_one_worker.py) — direct import
  - `test_a_view_while_a_turn_runs_writes_nothing_and_its_plan_is_applied_once`
- [tests/test_lesson_step_jobs.py](../../../../../../tests/test_lesson_step_jobs.py) — direct import
  - `test_closing_the_context_interrupts_a_step_before_its_request`
  - `test_the_rpcs_are_registered_desktop_only`
- [tests/test_mobile_allowlist.py](../../../../../../tests/test_mobile_allowlist.py) — direct import
  - `test_the_pinned_rd9a_rpcs_are_all_of_them`
  - `test_the_pinned_teacher_rpcs_are_all_of_them`
- [tests/test_notebook_lessons.py](../../../../../../tests/test_notebook_lessons.py) — direct import
  - `test_a_finished_lessons_notebook_is_a_review_and_writes_nothing`
  - `test_lesson_view_names_the_notebook_medium_only_when_the_lesson_has_one`
- [tests/test_reader_rd10_fix_sweep.py](../../../../../../tests/test_reader_rd10_fix_sweep.py) — direct import
  - `test_a_lesson_on_a_topic_whose_check_is_due_names_nothing_in_its_tab`
- [tests/test_reader_rd9a_lesson_windows.py](../../../../../../tests/test_reader_rd9a_lesson_windows.py) — direct import
  - `test_lesson_list_is_empty_with_lessons_off`
  - `test_lesson_list_names_each_lesson_with_its_additions_pad`
  - `test_review_replays_a_finished_lesson_with_no_model_call_and_no_write`
  - `test_the_rpc_is_registered_desktop_only_and_refuses_extra_fields`
- [tests/test_reader_rw5d_p4b_teacher_visuals.py](../../../../../../tests/test_reader_rw5d_p4b_teacher_visuals.py) — direct import
  - `test_lesson_turn_builds_the_visual_through_the_figure_service`
- [tests/test_teacher_from_check.py](../../../../../../tests/test_teacher_from_check.py) — direct import
  - `test_the_lesson_rpc_passes_the_episode_only_for_a_learner_s_own_start`
- [tests/test_teacher_te1_review_fixes.py](../../../../../../tests/test_teacher_te1_review_fixes.py) — direct import
  - `test_f11_the_sidecar_error_carries_the_lesson_id`
- [tests/test_teacher_te1_successor.py](../../../../../../tests/test_teacher_te1_successor.py) — direct import
  - `test_lesson_turn_refuses_with_the_switch_off`
  - `test_lesson_turn_runs_a_lesson_and_lesson_view_resumes_it`
- [tests/test_teacher_te1b_suggestions.py](../../../../../../tests/test_teacher_te1b_suggestions.py) — direct import
  - `test_start_opens_a_lesson_whose_origin_is_the_decision`
- [tests/test_teacher_te2_sidecar.py](../../../../../../tests/test_teacher_te2_sidecar.py) — direct import
  - `test_lesson_goal_and_open_lessons_through_the_handlers`
  - `test_the_rpcs_are_registered_desktop_only`
- [tests/test_teacher_te2log_activity.py](../../../../../../tests/test_teacher_te2log_activity.py) — direct import
  - `test_lesson_activity_is_a_desktop_only_rpc_that_records_intervals`
- [tests/test_teacher_te5_review_recovery.py](../../../../../../tests/test_teacher_te5_review_recovery.py) — direct import
  - `test_an_open_lesson_is_read_listed_and_closed_with_lessons_off`

## Modification guidance

- Change request/response adaptation or presentation here. Put reusable learning policy in its domain package, not in the adapter.
- Run the directly importing tests below, then the architecture/import-linter checks when imports or public ownership change.

### Regeneration and review checklist

1. Modify [src/learnloop_sidecar/handlers/lesson.py](../../../../../../src/learnloop_sidecar/handlers/lesson.py) and its owning tests.
2. Regenerate [[Module Catalog]] so imports, symbols, source provenance, and test anchors remain current.
3. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_validate.py`.
4. If ownership or workflow behavior changed, update the linked canonical concept or workflow note—not a duplicate explanation here.
