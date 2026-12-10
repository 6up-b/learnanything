---
title: "learnloop.teacher.checks"
type: "module-reference"
status: "current"
refactor_status: "ACTIVE"
version: "1.0.0"
source_path: "src/learnloop/teacher/checks.py"
source_paths:
  - "src/learnloop/teacher/checks.py"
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
  - "learnloop.teacher.checks module"
  - "src/learnloop/teacher/checks.py"
tags:
  - "docs/module"
  - "architecture/reference"
  - "refactor/active"
  - "layer/domain"
  - "package/learnloop-teacher"
---

# `learnloop.teacher.checks`

> [!info] Generated source reference
> Facts in this note are generated from the Python AST and repository tests, at the commit in [[Reference/_generated|Generated Reference Provenance]]. Purpose and change guidance are conservative inferences from those facts. Regenerate with `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_generate.py`; do not hand-edit generated sections.

Up: [[Reference/Modules/learnloop/teacher/_package|learnloop.teacher]] · Root: [[Module Catalog]] · Jump to [[#Public API|API]], [[#Who imports or calls it|callers]], [[#Tests that define behavior|tests]], or [[#Modification guidance|change guidance]].

## Why this module exists

`learnloop.teacher.checks` exists within [[Reference/Modules/learnloop/teacher/_package|learnloop.teacher]] to own the behavior summarized by its module contract: Lesson checks (spec_teacher_v1 §12, §12.1, §12.2): minted, held, graded blind, entered at a learned mass.

The authoritative system-level explanation remains in [[Architecture Overview]]; this note records where this source module participates rather than restating those concepts.

^module-purpose

## Source facts

| Fact | Value |
|---|---|
| Source | [src/learnloop/teacher/checks.py](../../../../../../src/learnloop/teacher/checks.py) |
| Source lines | 479 |
| Owning package | [[Reference/Modules/learnloop/teacher/_package|learnloop.teacher]] |
| Architecture layer | `domain` |
| Refactor status | `ACTIVE` |

## Public API

- `class CheckError(ValueError)` ([source](../../../../../../src/learnloop/teacher/checks.py), line 45)
  - `__init__(self, code: str, message: str) -> None` (line 46; internal)
- `check_item_id(lesson_id: str, check_ref: str) -> str` ([source](../../../../../../src/learnloop/teacher/checks.py), line 51)
- `render_prompt(check: CheckV1) -> str` ([source](../../../../../../src/learnloop/teacher/checks.py), line 55) — The item's prompt: the question, and its options for a choices check.
- `mint_check_item(root: Path, *, lesson_id: str, check_ref: str, check: CheckV1, learning_object_id: str, book: SourceBook, clock: Clock | None=None, loaded_vault: Any=None) -> Any` ([source](../../../../../../src/learnloop/teacher/checks.py), line 64) — Write the check's held item (vault YAML) and return it as written.
- `lesson_item(item: Any) -> bool` ([source](../../../../../../src/learnloop/teacher/checks.py), line 113)
- `cold_reference(vault: Any, repository: Any, learning_object_id: str, *, lesson_id: str, exclude: Sequence[str], lesson_item_ids: Sequence[str], node_id: str | None=None, prior_nodes: Sequence[Mapping[str, Any]]=(), draw: Any=DRAW_AT_LANDING, fixed: Mapping[str, str | None] | None=None) -> dict[str, Any]` ([source](../../../../../../src/learnloop/teacher/checks.py), line 125) — The committed cold item a node's retention forecast is about, as of now (§12.2; review F5): the item the delayed retention check would commit (``teacher.delayed``'s candidate rule and picker, excluding the lesson's own and shown items and their lineage), its IRT parameters (the…
- `check_mass(vault: Any, repository: Any, *, learning_object_id: str, tap: int | None, hedge: str | None, correctness: float, item: Any, as_of: str, p_teacher_retained: float | None, family: str, reference: Mapping[str, Any] | None=None) -> dict[str, Any]` ([source](../../../../../../src/learnloop/teacher/checks.py), line 188) — The mass this check enters mastery at, with every input (``weight_inputs``).
- `grade_checkpoint_key(attempt_id: str, item_id: str, answer: str) -> str` ([source](../../../../../../src/learnloop/teacher/checks.py), line 266)
- `grade_capture(vault: Any, repository: Any, client: Any, *, recovery: Any, context: Any, run_id: str, legacy_key: str, revisions: Mapping[str, Any]) -> Any` ([source](../../../../../../src/learnloop/teacher/checks.py), line 270) — The capture of one lesson grade (lesson steps spec §8.1): at the capture tag the paid-result row (``lesson_check:<attempt>``, the complete request's hash, binding ``run_id``) in state ``retained``; below it the grade under the answer's identity, as it was kept.
- `grade_answer(vault: Any, repository: Any, client: Any, *, item: Any, attempt_id: str, answer: str, runtime: Any=None, clock: Clock | None=None) -> tuple[Any, str]` ([source](../../../../../../src/learnloop/teacher/checks.py), line 306) — The blind grader's validated grade of ``answer`` (the answer only), as a ResolvedGrade, and its run id.
- `prepare_check_attempt(vault: Any, repository: Any, *, item: Any, attempt_id: str, answer: str, grade: Any, grading_source: str, grading_run_id: str, tap: int | None, clock: Clock | None, evidence_submission_id: str | None=None) -> Any` ([source](../../../../../../src/learnloop/teacher/checks.py), line 409)
- `record_answered_check(vault: Any, repository: Any, *, lesson_id: str, node_id: str, check_ref: str, item: Any, prepared: Any, tap: int | None, mass: Mapping[str, Any], created_at: str, forecast_correct_key: str | None, forecast_retained_key: str | None, clock: Clock | None=None) -> Any` ([source](../../../../../../src/learnloop/teacher/checks.py), line 425) — One transaction: the ``lesson_checks`` row (the mass the attempt step reads), then the attempt.
- `withdraw_check(repository: Any, *, lesson_id: str, node_id: str, check_ref: str, item: Any, overlap: float, created_at: str) -> str` ([source](../../../../../../src/learnloop/teacher/checks.py), line 455)

### Module constants

- `LESSON_MECHANISM` ([src/learnloop/teacher/checks.py](../../../../../../src/learnloop/teacher/checks.py), line 39)
- `CHECK_ATTEMPT_TYPE` ([src/learnloop/teacher/checks.py](../../../../../../src/learnloop/teacher/checks.py), line 40)
- `ENTRY_SURFACE` ([src/learnloop/teacher/checks.py](../../../../../../src/learnloop/teacher/checks.py), line 41)
- `EVIDENCE_ORIGIN` ([src/learnloop/teacher/checks.py](../../../../../../src/learnloop/teacher/checks.py), line 42)
- `DRAW_AT_LANDING` ([src/learnloop/teacher/checks.py](../../../../../../src/learnloop/teacher/checks.py), line 122)
- `GRADE_CHECKPOINT_PURPOSE` ([src/learnloop/teacher/checks.py](../../../../../../src/learnloop/teacher/checks.py), line 263)

### Explicit exports

`__all__` declares:

- `CHECK_ATTEMPT_TYPE`
- `CheckError`
- `LESSON_MECHANISM`
- `check_item_id`
- `check_mass`
- `grade_answer`
- `lesson_item`
- `mint_check_item`
- `record_answered_check`
- `render_prompt`
- `withdraw_check`

## Internal implementation anchors

- `_validated(proposal: Any, *, attempt_id: str, item: Any, vault: Any, answer: str) -> Any` ([source](../../../../../../src/learnloop/teacher/checks.py), line 251)
- `_refused_grade(repository: Any, paid: Any, key: str, saved: Mapping[str, Any] | None, *, reason: str) -> None` ([source](../../../../../../src/learnloop/teacher/checks.py), line 295) — The door's validation refused a kept grade: never restored again (a paid row ``rejected``; one kept under the answer's identity dropped, by its exact stored value).

## Who imports or calls it

> [!note] Static evidence boundary
> “Calls” below means a direct call through a statically imported name that the AST can resolve. Registry, entry-point, reflection, and string-based dispatch can add runtime consumers.

- [[Reference/Modules/learnloop/teacher/probes|learnloop.teacher.probes]] — imports `module`; statically calls `grade_answer`
- [[Reference/Modules/learnloop/teacher/service|learnloop.teacher.service]] — imports `module`; statically calls `check_mass`, `cold_reference`, `grade_answer`, `lesson_item`, `mint_check_item`, `prepare_check_attempt`, `record_answered_check`, `withdraw_check`

### Repository tooling consumers

- [scripts/reveal_stored_collect.py](../../../../../../scripts/reveal_stored_collect.py); calls `render_prompt`

## Dependencies

### LearnLoop dependencies

- [[Reference/Modules/learnloop/ai/execution|learnloop.ai.execution]] — imports `content_key`; calls `content_key`
- [[Reference/Modules/learnloop/ai/runs|learnloop.ai.runs]] — imports `finish_agent_run`; calls `finish_agent_run`
- [[Reference/Modules/learnloop/algorithm_versions|learnloop.algorithm_versions]] — imports `LESSON_WEIGHT_CURVE_VERSIONS`, `delayed_generated_on`, `retention_forecast_shares_allocation`; calls `delayed_generated_on`, `retention_forecast_shares_allocation`
- [[Reference/Modules/learnloop/attempts/ai_contracts|learnloop.attempts.ai_contracts]] — imports `GradingProposal`
- [[Reference/Modules/learnloop/attempts/attempts|learnloop.attempts.attempts]] — imports `ApplyAttemptInput`, `AttemptDraft`, `AttemptValidationError`, `GradeAttribution`, `ResolvedGrade`, `agent_run_provider_fields`, `apply_attempt`, `with_grade_forecast`; calls `ApplyAttemptInput`, `AttemptDraft`, `AttemptValidationError`, `GradeAttribution`, `ResolvedGrade`, `agent_run_provider_fields`, `apply_attempt`, `with_grade_forecast`
- [[Reference/Modules/learnloop/attempts/evidence|learnloop.attempts.evidence]] — imports `attempt_evidence_mass`; calls `attempt_evidence_mass`
- [[Reference/Modules/learnloop/attempts/grading|learnloop.attempts.grading]] — imports `GradingValidationError`, `build_grading_context`, `request_vault_grading_proposal`, `validate_codex_grading_proposal`, `vault_grading_calibration_identity`, `vault_grading_run_identity`, `vault_request_context`; calls `build_grading_context`, `request_vault_grading_proposal`, `validate_codex_grading_proposal`, `vault_grading_calibration_identity`, `vault_grading_run_identity`, `vault_request_context`
- [[Reference/Modules/learnloop/attempts/grading_support|learnloop.attempts.grading_support]] — imports `module`; calls `find_paid`, `grading_request`
- [[Reference/Modules/learnloop/attempts/paid_grades|learnloop.attempts.paid_grades]] — imports `module`; calls `operation`, `restored_proposal`, `revisions`
- [[Reference/Modules/learnloop/attempts/paid_results|learnloop.attempts.paid_results]] — imports `module`; calls `Paid`, `published`, `reject`, `retained_row`, `validated`
- [[Reference/Modules/learnloop/clock|learnloop.clock]] — imports `Clock`, `utc_now_iso`; calls `utc_now_iso`
- [[Reference/Modules/learnloop/db/stores/lessons|learnloop.db.stores.lessons]] — imports `module`; calls `insert_check`
- [[Reference/Modules/learnloop/db/stores/model_calls|learnloop.db.stores.model_calls]] — imports `PaidCapture`, `capture_window`; calls `PaidCapture`, `capture_window`
- [[Reference/Modules/learnloop/ids|learnloop.ids]] — imports `new_ulid`; calls `new_ulid`
- [[Reference/Modules/learnloop/ingest/locators|learnloop.ingest.locators]] — imports `BLOCK_SPAN_V1`, `format_block_span`; calls `format_block_span`
- [[Reference/Modules/learnloop/learner/lesson_weight|learnloop.learner.lesson_weight]] — imports `module`; calls `CheckSensitivity`, `confidence_term`, `pool_implied_mass`, `posterior_after`, `predicted_success`, `prediction_term`, `replay_state`
- [[Reference/Modules/learnloop/learner/mastery|learnloop.learner.mastery]] — imports `initial_mastery_state_for_learning_object`, `item_irt_params`; calls `initial_mastery_state_for_learning_object`, `item_irt_params`
- [[Reference/Modules/learnloop/learner_protection|learnloop.learner_protection]] — imports `withheld_items`; calls `withheld_items`
- [[Reference/Modules/learnloop/teacher/brief|learnloop.teacher.brief]] — imports `SourceBook`, `lo_prediction`; calls `lo_prediction`
- [[Reference/Modules/learnloop/teacher/contracts|learnloop.teacher.contracts]] — imports `CheckV1`
- [[Reference/Modules/learnloop/teacher/delayed|learnloop.teacher.delayed]] — imports `module`; calls `_attempted`, `_revealed`, `candidates`, `due_days`, `lineage`, `node_seed`, `pick`, `reserved_check_items`, `retention_picks`, `retention_seed_key`
- [[Reference/Modules/learnloop/teacher/delayed_draw|learnloop.teacher.delayed_draw]] — imports `GENERATED`, `source_draw`; calls `source_draw`
- [[Reference/Modules/learnloop/vault/loader|learnloop.vault.loader]] — imports `load_practice_item_file`; calls `load_practice_item_file`
- [[Reference/Modules/learnloop/vault/models|learnloop.vault.models]] — imports `PracticeItem`
- [[Reference/Modules/learnloop/vault/writer|learnloop.vault.writer]] — imports `upsert_practice_item`; calls `upsert_practice_item`

### Platform and third-party dependencies

- Standard library: `__future__`, `collections`, `pathlib`, `typing`
- Third party: none imported directly

## Larger workflow participation

Use this module in context through:

- [[Initialize a Vault]]
- [[Start a Learning Cycle]]

Static participation evidence comes from [[Reference/Modules/learnloop/teacher/probes|learnloop.teacher.probes]], [[Reference/Modules/learnloop/teacher/service|learnloop.teacher.service]].

The workflow notes own end-to-end sequencing; this reference owns only the module-level source map, contracts, and change surface.

## Tests that define behavior

- [tests/teacher_te6_helpers.py](../../../../../../tests/teacher_te6_helpers.py) — direct import
- [tests/test_assessment_hold_readers.py](../../../../../../tests/test_assessment_hold_readers.py) — direct import
- [tests/test_data_capture_a6_delayed_pick.py](../../../../../../tests/test_data_capture_a6_delayed_pick.py) — direct import
  - `test_a_retention_forecasts_item_answered_before_commitment_is_marked_on_the_commitment`
  - `test_each_landed_nodes_retention_forecast_targets_the_item_it_is_committed`
  - `test_the_lessons_forecast_reference_is_the_item_the_check_would_commit`
- [tests/test_difficulty_kinds_apart.py](../../../../../../tests/test_difficulty_kinds_apart.py) — direct import
- [tests/test_lesson_answer_turns.py](../../../../../../tests/test_lesson_answer_turns.py) — direct import
- [tests/test_lesson_close_keeps_saved_answer.py](../../../../../../tests/test_lesson_close_keeps_saved_answer.py) — direct import
- [tests/test_lesson_steps_ls1.py](../../../../../../tests/test_lesson_steps_ls1.py) — direct import
- [tests/test_lesson_steps_ls5.py](../../../../../../tests/test_lesson_steps_ls5.py) — direct import
- [tests/test_lesson_weight_fit_reads.py](../../../../../../tests/test_lesson_weight_fit_reads.py) — direct import
  - `test_a_grade_committing_while_a_check_is_weighed_waits_for_the_check`
- [tests/test_lesson_weight_fit_trajectory.py](../../../../../../tests/test_lesson_weight_fit_trajectory.py) — direct import
  - `test_a_flat_response_keeps_the_learned_mass`
- [tests/test_paid_result_recovery.py](../../../../../../tests/test_paid_result_recovery.py) — direct import
  - `test_a_lesson_check_grade_is_kept_per_request_and_a_rubric_edit_is_a_new_request`
- [tests/test_teacher_te2_review_fixes.py](../../../../../../tests/test_teacher_te2_review_fixes.py) — direct import
- [tests/test_teacher_te5_review_recovery.py](../../../../../../tests/test_teacher_te5_review_recovery.py) — direct import
  - `test_a_graded_answer_survives_a_crash_and_is_graded_once`
  - `test_an_edited_answer_refused_by_the_budget_is_saved_as_typed`
- [tests/test_teacher_te6_coldness.py](../../../../../../tests/test_teacher_te6_coldness.py) — direct import
  - `test_an_exposure_between_opening_and_submitting_makes_the_answer_primed_and_the_check_exposed`
- [tests/test_teacher_te6_content_access.py](../../../../../../tests/test_teacher_te6_content_access.py) — direct import
- [tests/test_teacher_te6_delayed_doors.py](../../../../../../tests/test_teacher_te6_delayed_doors.py) — direct import
- [tests/test_teacher_te6_delayed_evidence.py](../../../../../../tests/test_teacher_te6_delayed_evidence.py) — direct import
- [tests/test_teacher_te6_retry_and_exposure.py](../../../../../../tests/test_teacher_te6_retry_and_exposure.py) — direct import
- [tests/test_teacher_te8a_serve_screen.py](../../../../../../tests/test_teacher_te8a_serve_screen.py) — direct import
  - `test_below_the_tag_a_served_question_writes_no_reveal_and_freezes_only_its_own_item`

## Modification guidance

- Make changes here when the responsibility remains checks within learnloop.teacher; otherwise move the behavior to its owning boundary.
- Run the directly importing tests below, then the architecture/import-linter checks when imports or public ownership change.
- Treat `__all__` as an intentional compatibility surface and update consumers and documentation when it changes.

### Regeneration and review checklist

1. Modify [src/learnloop/teacher/checks.py](../../../../../../src/learnloop/teacher/checks.py) and its owning tests.
2. Regenerate [[Module Catalog]] so imports, symbols, source provenance, and test anchors remain current.
3. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_validate.py`.
4. If ownership or workflow behavior changed, update the linked canonical concept or workflow note—not a duplicate explanation here.
