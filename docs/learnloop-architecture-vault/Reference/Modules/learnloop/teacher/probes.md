---
title: "learnloop.teacher.probes"
type: "module-reference"
status: "current"
refactor_status: "ACTIVE"
version: "1.0.0"
source_path: "src/learnloop/teacher/probes.py"
source_paths:
  - "src/learnloop/teacher/probes.py"
generated: true
generated_at: "2026-11-02"
package: "learnloop.teacher"
layer: "domain"
concepts:
  - "Architecture Overview"
workflows:
  - "Initialize a Vault"
  - "Start a Learning Cycle"
aliases:
  - "learnloop.teacher.probes module"
  - "src/learnloop/teacher/probes.py"
tags:
  - "docs/module"
  - "architecture/reference"
  - "refactor/active"
  - "layer/domain"
  - "package/learnloop-teacher"
---

# `learnloop.teacher.probes`

> [!info] Generated source reference
> Facts in this note are generated from the Python AST and repository tests, at the commit in [[Reference/_generated|Generated Reference Provenance]]. Purpose and change guidance are conservative inferences from those facts. Regenerate with `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_generate.py`; do not hand-edit generated sections.

Up: [[Reference/Modules/learnloop/teacher/_package|learnloop.teacher]] · Root: [[Module Catalog]] · Jump to [[#Public API|API]], [[#Who imports or calls it|callers]], [[#Tests that define behavior|tests]], or [[#Modification guidance|change guidance]].

## Why this module exists

`learnloop.teacher.probes` exists within [[Reference/Modules/learnloop/teacher/_package|learnloop.teacher]] to own the behavior summarized by its module contract: Probes inside a lesson.

The authoritative system-level explanation remains in [[Architecture Overview]]; this note records where this source module participates rather than restating those concepts.

^module-purpose

## Source facts

| Fact | Value |
|---|---|
| Source | [src/learnloop/teacher/probes.py](../../../../../../src/learnloop/teacher/probes.py) |
| Source lines | 677 |
| Owning package | [[Reference/Modules/learnloop/teacher/_package|learnloop.teacher]] |
| Architecture layer | `domain` |
| Refactor status | `ACTIVE` |

## Public API

- `held_serving(held: bool) -> Iterator[None]` ([source](../../../../../../src/learnloop/teacher/probes.py), line 67) — Reads made for a desk window (``held``): a ready probe is not served (no first-serve claim, no question).
- `serving_held() -> bool` ([source](../../../../../../src/learnloop/teacher/probes.py), line 77)
- `class Probe` ([source](../../../../../../src/learnloop/teacher/probes.py), line 83) — One probe of a lesson, read back from its ledger.
  - `unanswered(self) -> bool` (line 100; public)
- `probes(turns: Sequence[Mapping[str, Any]]) -> list[Probe]` ([source](../../../../../../src/learnloop/teacher/probes.py), line 104) — Every probe of a lesson, in request order, with its current status.
- `unanswered(turns: Sequence[Mapping[str, Any]]) -> Probe | None` ([source](../../../../../../src/learnloop/teacher/probes.py), line 134)
- `open_probe(turns: Sequence[Mapping[str, Any]]) -> Probe | None` ([source](../../../../../../src/learnloop/teacher/probes.py), line 138) — The probe being answered (served, no answer yet): the teacher is silent until its grade is back.
- `contract_problem(vault: Any, state: Any, turn_obj: Any, index: int, request: Any) -> str | None` ([source](../../../../../../src/learnloop/teacher/probes.py), line 149) — A correctable problem with a ``serve_probe`` request, named by location (never by text), or None.
- `logged_fields(turn_obj: Any) -> list[tuple[str, str]]` ([source](../../../../../../src/learnloop/teacher/probes.py), line 174) — ``(location, text)`` of a probe or gap request's words a ledger entry or a row keeps: a probe's readings and node, a gap's words and ref.
- `request(vault: Any, repository: Any, state: Any, turn_obj: Any, req: Any, *, append: Callable[..., Any], effect_refs: Mapping[str, Any] | None, family: str, prompt: str, doctrine: str, model: str | None, clock: Clock | None) -> dict[str, Any]` ([source](../../../../../../src/learnloop/teacher/probes.py), line 191) — The probe's request: the ledger entry, the forecast receipt (before any serve), the generation job and the episode row, in the caller's transaction.
- `pending_request(repository: Any, lesson_id: str, node_id: str) -> tuple[dict[str, Any] | None, Probe | None]` ([source](../../../../../../src/learnloop/teacher/probes.py), line 251) — The lesson and its probe on ``node_id`` (the worker's read), or Nones.
- `record_ready(vault: Any, repository: Any, *, lesson_id: str, node_id: str, item_id: str, receipt: Mapping[str, Any], clock: Clock | None=None, terminal: Callable[[Any], Any] | None=None) -> bool` ([source](../../../../../../src/learnloop/teacher/probes.py), line 258) — The generated question is admitted: its ``probe_ready`` entry with the admission receipt.
- `record_refused(vault: Any, repository: Any, *, lesson_id: str, node_id: str, reason: str, clock: Clock | None=None, terminal: Callable[[Any], Any] | None=None, check: str | None=None) -> bool` ([source](../../../../../../src/learnloop/teacher/probes.py), line 287) — No question passed: the ``probe_refused`` entry and its episode closed ``refused`` with the reason.
- `reconcile_lock_failures(vault: Any, repository: Any, lesson_id: str, turns: Sequence[Mapping[str, Any]], *, clock: Clock | None=None) -> bool` ([source](../../../../../../src/learnloop/teacher/probes.py), line 319) — A probe whose generation job ended ``failed`` because the lesson lock could not be opened is still ``preparing`` (nothing could be written into the lesson then).
- `serve(vault: Any, repository: Any, lesson: Mapping[str, Any], turns: Sequence[Mapping[str, Any]], *, clock: Clock | None=None, account: Callable[..., list[dict[str, Any]]] | None=None) -> dict[str, Any] | None` ([source](../../../../../../src/learnloop/teacher/probes.py), line 360) — The question the screen may show now: a served probe again (the same administration), or a ready one served now (follow-up generation's atomic first-serve claim, surface ``lesson``, and its ``probe_served`` entry, before any text leaves).
- `served_question(turns: Sequence[Mapping[str, Any]], probe_ref: str) -> str | None` ([source](../../../../../../src/learnloop/teacher/probes.py), line 421) — The question a probe's first serve displayed (recorded on its ``probe_served`` row), or None for a row written before the question was recorded.
- `retire(vault: Any, repository: Any, lesson: Mapping[str, Any], turns: Sequence[Mapping[str, Any]], probe: Probe, *, reason: str, clock: Clock | None=None, on_retired: Callable[[Any, str], None] | None=None) -> None` ([source](../../../../../../src/learnloop/teacher/probes.py), line 432) — Retire an unanswered probe unused ("Teach it anyway", the lesson's close, an unservable item): its queued job is skipped, a generated item retired (follow-up generation's ledger: no door opens it again), a ``probe_retired`` entry, and its episode closed ``retired``.
- `class StaleProbe(ValueError)` ([source](../../../../../../src/learnloop/teacher/probes.py), line 458) — The prepared answer lost its probe before it could commit.
- `record_answer(vault: Any, repository: Any, lesson: Mapping[str, Any], probe: Probe, *, answer: str | None, tap: int | None, grading_client: Any, grading_source: str, clock: Clock | None=None, taught: Sequence[str]=(), account: Callable[..., list[dict[str, Any]]] | None=None, on_answer: Callable[[Any, str], None] | None=None) -> dict[str, Any]` ([source](../../../../../../src/learnloop/teacher/probes.py), line 477) — The learner's answer to the open probe: blind-graded (the answer only), one ``diagnostic_probe`` attempt at full evidence through the attempts path, its independence from the reveal ledger's topic-wide check (carried into the attempt's activity class), the item retired (never se…
- `finish_recorded(vault: Any, repository: Any, lesson: Mapping[str, Any], turns: Sequence[Mapping[str, Any]], *, clock: Clock | None=None, account: Callable[..., list[dict[str, Any]]] | None=None) -> bool` ([source](../../../../../../src/learnloop/teacher/probes.py), line 628) — The view's recovery (no model call): a served probe whose attempt is already recorded but whose result is not (an interrupted write left by a version that wrote the two in separate transactions) is finished from the stored attempt, so its result reaches the feed and the teacher…
- `transcript_entry(entry: Mapping[str, Any]) -> dict[str, Any] | None` ([source](../../../../../../src/learnloop/teacher/probes.py), line 645) — A probe step as the teacher reads it (TE2 lessons only), or None: never the question's key or rubric.

### Module constants

- `REQUEST` ([src/learnloop/teacher/probes.py](../../../../../../src/learnloop/teacher/probes.py), line 42)
- `READY` ([src/learnloop/teacher/probes.py](../../../../../../src/learnloop/teacher/probes.py), line 43)
- `REFUSED` ([src/learnloop/teacher/probes.py](../../../../../../src/learnloop/teacher/probes.py), line 44)
- `SERVED` ([src/learnloop/teacher/probes.py](../../../../../../src/learnloop/teacher/probes.py), line 45)
- `ANSWER` ([src/learnloop/teacher/probes.py](../../../../../../src/learnloop/teacher/probes.py), line 46)
- `RESULT` ([src/learnloop/teacher/probes.py](../../../../../../src/learnloop/teacher/probes.py), line 47)
- `RETIRED` ([src/learnloop/teacher/probes.py](../../../../../../src/learnloop/teacher/probes.py), line 48)
- `REFUSAL_REASONS` ([src/learnloop/teacher/probes.py](../../../../../../src/learnloop/teacher/probes.py), line 50)
- `ATTEMPT_TYPE` ([src/learnloop/teacher/probes.py](../../../../../../src/learnloop/teacher/probes.py), line 52)
- `ENTRY_SURFACE` ([src/learnloop/teacher/probes.py](../../../../../../src/learnloop/teacher/probes.py), line 53)
- `EVIDENCE_ORIGIN` ([src/learnloop/teacher/probes.py](../../../../../../src/learnloop/teacher/probes.py), line 54)
- `PREPARING` ([src/learnloop/teacher/probes.py](../../../../../../src/learnloop/teacher/probes.py), line 56)
- `WAITING` ([src/learnloop/teacher/probes.py](../../../../../../src/learnloop/teacher/probes.py), line 59)
- `WAITING_FOR_STEP` ([src/learnloop/teacher/probes.py](../../../../../../src/learnloop/teacher/probes.py), line 61)
- `_HELD` ([src/learnloop/teacher/probes.py](../../../../../../src/learnloop/teacher/probes.py), line 63)
- `NOT_PREPARED` ([src/learnloop/teacher/probes.py](../../../../../../src/learnloop/teacher/probes.py), line 79)
- `LOCK_UNAVAILABLE_ERROR` ([src/learnloop/teacher/probes.py](../../../../../../src/learnloop/teacher/probes.py), line 316)

### Explicit exports

`__all__` declares:

- `ANSWER`
- `ATTEMPT_TYPE`
- `LOCK_UNAVAILABLE_ERROR`
- `NOT_PREPARED`
- `PREPARING`
- `Probe`
- `READY`
- `REFUSAL_REASONS`
- `REFUSED`
- `REQUEST`
- `RESULT`
- `RETIRED`
- `SERVED`
- `contract_problem`
- `finish_recorded`
- `logged_fields`
- `open_probe`
- `pending_request`
- `probes`
- `record_answer`
- `record_ready`
- `record_refused`
- `request`
- `retire`
- `serve`
- `transcript_entry`
- `unanswered`

## Internal implementation anchors

- `_probe_of(connection: Any, lesson_id: str, node_id: str) -> tuple[dict[str, Any] | None, Probe | None]` ([source](../../../../../../src/learnloop/teacher/probes.py), line 243)
- `_close_episode(repository: Any, lesson_id: str, probe: Probe, *, closed_at: str, reason: str, outcome: Mapping[str, Any]) -> None` ([source](../../../../../../src/learnloop/teacher/probes.py), line 343) — Close the probe's own episode row (opened by its request), once.
- `_current(connection: Any, lesson_id: str, ref: str) -> Probe | None` ([source](../../../../../../src/learnloop/teacher/probes.py), line 462)
- `_stored_feedback(repository: Any, attempt_id: str) -> str | None` ([source](../../../../../../src/learnloop/teacher/probes.py), line 466) — The grader's feedback an already-recorded attempt was shown with (its saved completion), or None.

## Who imports or calls it

> [!note] Static evidence boundary
> “Calls” below means a direct call through a statically imported name that the AST can resolve. Registry, entry-point, reflection, and string-based dispatch can add runtime consumers.

- [[Reference/Modules/learnloop/followup_run/jobs|learnloop.followup_run.jobs]] — imports `LOCK_UNAVAILABLE_ERROR`
- [[Reference/Modules/learnloop/followup_run/lesson_probe|learnloop.followup_run.lesson_probe]] — imports `module`; statically calls `pending_request`, `record_ready`, `record_refused`
- [[Reference/Modules/learnloop/teacher/compaction|learnloop.teacher.compaction]] — imports `module`; statically calls `probes`
- [[Reference/Modules/learnloop/teacher/displays|learnloop.teacher.displays]] — imports `module`; statically calls `probes`
- [[Reference/Modules/learnloop/teacher/service|learnloop.teacher.service]] — imports `module`; statically calls `contract_problem`, `finish_recorded`, `logged_fields`, `open_probe`, `probes`, `reconcile_lock_failures`, `record_answer`, `request`, `retire`, `serve`, `serving_held`, `transcript_entry`, `unanswered`
- [[Reference/Modules/learnloop_sidecar/handlers/lesson|learnloop_sidecar.handlers.lesson]] — imports `module`; statically calls `held_serving`

## Dependencies

### LearnLoop dependencies

- [[Reference/Modules/learnloop/attempts/attempts|learnloop.attempts.attempts]] — imports `ApplyAttemptInput`, `AttemptDraft`, `apply_attempt`, `with_grade_forecast`; calls `ApplyAttemptInput`, `AttemptDraft`, `apply_attempt`, `with_grade_forecast`
- [[Reference/Modules/learnloop/attempts/evidence_capture|learnloop.attempts.evidence_capture]] — imports `module`; calls `at_lesson_probe`
- [[Reference/Modules/learnloop/attempts/grading|learnloop.attempts.grading]] — imports `vault_grading_calibration_identity`; calls `vault_grading_calibration_identity`
- [[Reference/Modules/learnloop/attempts/paid_grades|learnloop.attempts.paid_grades]] — imports `module`; calls `operation`
- [[Reference/Modules/learnloop/attempts/paid_results|learnloop.attempts.paid_results]] — imports `module`; calls `published`
- [[Reference/Modules/learnloop/attempts/reveal_decisions|learnloop.attempts.reveal_decisions]] — imports `decision_knowledge`, `stamp_watermark`; calls `decision_knowledge`, `stamp_watermark`
- [[Reference/Modules/learnloop/attempts/reveal_ledger|learnloop.attempts.reveal_ledger]] — imports `production_admissibility`, `record_reveal_strict`; calls `production_admissibility`, `record_reveal_strict`
- [[Reference/Modules/learnloop/clock|learnloop.clock]] — imports `Clock`, `utc_now_iso`; calls `utc_now_iso`
- [[Reference/Modules/learnloop/db/stores/lessons|learnloop.db.stores.lessons]] — imports `module`; calls `append_turn`, `lesson`, `turns`
- [[Reference/Modules/learnloop/followup_serve/identity|learnloop.followup_serve.identity]] — imports `module`; calls `claim_serve`, `retire`
- [[Reference/Modules/learnloop/followup_serve/queue|learnloop.followup_serve.queue]] — imports `lesson_dedupe_key`, `module`; calls `enqueue_lesson`, `lesson_dedupe_key`, `skip_lesson_job`
- [[Reference/Modules/learnloop/ids|learnloop.ids]] — imports `new_ulid`; calls `new_ulid`
- [[Reference/Modules/learnloop/scheduling/forecast_receipts|learnloop.scheduling.forecast_receipts]] — imports `ForecastReceipt`, `LESSON_PROBE_ATTEMPT`, `LESSON_PROBE_CORRECT`, `record_receipts`; calls `ForecastReceipt`, `record_receipts`
- [[Reference/Modules/learnloop/serve_eligibility|learnloop.serve_eligibility]] — imports `repository_knowledge`; calls `repository_knowledge`
- [[Reference/Modules/learnloop/teacher/checks|learnloop.teacher.checks]] — imports `module`; calls `grade_answer`
- [[Reference/Modules/learnloop/teacher/episodes|learnloop.teacher.episodes]] — imports `module`; calls `close_one`, `node_known`, `node_lo`, `open_episode`
- [[Reference/Modules/learnloop/teacher/exposure|learnloop.teacher.exposure]] — imports `EXPOSURE_KEY`, `exposed_identities`; calls `exposed_identities`
- [[Reference/Modules/learnloop/teacher/guards|learnloop.teacher.guards]] — imports `module`; calls `reserved_book`, `shown_feedback`
- [[Reference/Modules/learnloop/teacher/inventory|learnloop.teacher.inventory]] — imports `module`; calls `at_boundary`, `pinned`
- [[Reference/Modules/learnloop/teacher/te2|learnloop.teacher.te2]] — imports `LESSON_SURFACE`
- [[Reference/Modules/learnloop/tutor/tutor_qa|learnloop.tutor.tutor_qa]] — imports `answer_leak_overlap`; calls `answer_leak_overlap`

### Platform and third-party dependencies

- Standard library: `__future__`, `collections`, `contextlib`, `contextvars`, `dataclasses`, `typing`
- Third party: none imported directly

## Larger workflow participation

Use this module in context through:

- [[Initialize a Vault]]
- [[Start a Learning Cycle]]

Static participation evidence comes from [[Reference/Modules/learnloop/followup_run/jobs|learnloop.followup_run.jobs]], [[Reference/Modules/learnloop/followup_run/lesson_probe|learnloop.followup_run.lesson_probe]], [[Reference/Modules/learnloop/teacher/compaction|learnloop.teacher.compaction]], [[Reference/Modules/learnloop/teacher/displays|learnloop.teacher.displays]], [[Reference/Modules/learnloop/teacher/service|learnloop.teacher.service]] and 1 more.

The workflow notes own end-to-end sequencing; this reference owns only the module-level source map, contracts, and change surface.

## Tests that define behavior

- [tests/teacher_te2_probes_helpers.py](../../../../../../tests/teacher_te2_probes_helpers.py) — direct import
- [tests/test_lesson_answer_turns.py](../../../../../../tests/test_lesson_answer_turns.py) — direct import
  - `test_a_budget_refused_probe_answer_is_saved_unassessed_with_the_close`
  - `test_a_lesson_probe_answer_turn_commits_with_its_grade`
- [tests/test_lesson_close_keeps_saved_answer.py](../../../../../../tests/test_lesson_close_keeps_saved_answer.py) — direct import
  - `test_a_saved_probe_answer_is_kept_unassessed_and_the_probe_retires_as_with_the_budget_close`
  - `test_stop_keeps_a_saved_probe_answer`
- [tests/test_lesson_replies.py](../../../../../../tests/test_lesson_replies.py) — direct import
- [tests/test_lesson_steps_ls1.py](../../../../../../tests/test_lesson_steps_ls1.py) — direct import
  - `test_ls1_3_a_question_made_ready_during_the_recap_is_retired_once`
- [tests/test_lesson_steps_ls2.py](../../../../../../tests/test_lesson_steps_ls2.py) — direct import
  - `test_ls2_3_a_view_while_another_process_holds_the_lock_writes_nothing_and_the_next_holder_writes_once`
  - `test_ls2_4_a_probe_generated_while_a_step_runs_commits_after_the_step_once`
  - `test_ls2_4_a_report_whose_lease_was_taken_over_publishes_once_and_the_job_still_ends`
  - `test_ls2_4_probe_ready_and_the_jobs_terminal_state_commit_in_one_transaction`
  - `test_ls2_5_a_stop_while_the_final_refusal_waits_for_the_lock_ends_the_wait_and_writes_nothing`
  - `test_ls2_7_a_probe_stranded_while_the_lock_was_unavailable_is_refused_once_the_lock_is_back`
  - `test_ls2_7_an_unopenable_lock_file_refuses_writers_and_held_requests`
- [tests/test_lesson_steps_ls2_census.py](../../../../../../tests/test_lesson_steps_ls2_census.py) — direct import
  - `test_ls2_8_every_outbox_write_of_probe_answers_teach_anyway_and_topic_commands_holds_the_lock`
- [tests/test_lesson_steps_ls3_bindings.py](../../../../../../tests/test_lesson_steps_ls3_bindings.py) — direct import
  - `test_a_probe_answer_with_another_confidence_is_returned`
  - `test_a_protection_close_keeps_a_saved_probe_answer_with_no_attempt_grade_or_evidence`
- [tests/test_lesson_steps_ls3_table.py](../../../../../../tests/test_lesson_steps_ls3_table.py) — direct import
- [tests/test_reader_rd9a_fix.py](../../../../../../tests/test_reader_rd9a_fix.py) — direct import
  - `test_a_quick_question_is_never_served_or_answered_in_a_desk_window`
- [tests/test_te3a_lesson_opportunity.py](../../../../../../tests/test_te3a_lesson_opportunity.py) — direct import
  - `test_landing_r1_a_probe_lesson_freezes_every_display_and_its_receipt_is_judged_not_failed_closed`
- [tests/test_teacher_te2_probes.py](../../../../../../tests/test_teacher_te2_probes.py) — direct import
  - `test_a_late_question_is_retired_as_it_lands`
  - `test_a_probe_is_generated_once_served_cold_and_never_again`
  - `test_a_reserved_question_match_gives_no_probe`
- [tests/test_teacher_te2_review_fixes.py](../../../../../../tests/test_teacher_te2_review_fixes.py) — direct import
  - `test_f3_a_fault_after_the_attempt_rolls_everything_back_and_the_answer_can_be_sent_again`
  - `test_f3_a_second_submit_of_an_answered_probe_returns_its_result`
- [tests/test_teacher_te5_review_evidence.py](../../../../../../tests/test_teacher_te5_review_evidence.py) — direct import
  - `test_teaching_on_an_itemless_topic_makes_a_generated_probe_on_it_dependent`
- [tests/test_teacher_te8a_serve_screen.py](../../../../../../tests/test_teacher_te8a_serve_screen.py) — direct import
  - `test_a_probe_whose_premise_gives_the_answer_exposes_the_check_answered_or_retired_unanswered`
  - `test_a_served_probe_whose_item_cannot_be_read_back_leaves_the_check_unserved_and_screened_again`

## Modification guidance

- Make changes here when the responsibility remains probes within learnloop.teacher; otherwise move the behavior to its owning boundary.
- Run the directly importing tests below, then the architecture/import-linter checks when imports or public ownership change.
- Treat `__all__` as an intentional compatibility surface and update consumers and documentation when it changes.

### Regeneration and review checklist

1. Modify [src/learnloop/teacher/probes.py](../../../../../../src/learnloop/teacher/probes.py) and its owning tests.
2. Regenerate [[Module Catalog]] so imports, symbols, source provenance, and test anchors remain current.
3. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_validate.py`.
4. If ownership or workflow behavior changed, update the linked canonical concept or workflow note—not a duplicate explanation here.
