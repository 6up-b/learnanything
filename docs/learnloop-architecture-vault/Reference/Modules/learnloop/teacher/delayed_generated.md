---
title: "learnloop.teacher.delayed_generated"
type: "module-reference"
status: "current"
refactor_status: "ACTIVE"
version: "1.0.0"
source_path: "src/learnloop/teacher/delayed_generated.py"
source_paths:
  - "src/learnloop/teacher/delayed_generated.py"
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
  - "learnloop.teacher.delayed_generated module"
  - "src/learnloop/teacher/delayed_generated.py"
tags:
  - "docs/module"
  - "architecture/reference"
  - "refactor/active"
  - "layer/domain"
  - "package/learnloop-teacher"
---

# `learnloop.teacher.delayed_generated`

> [!info] Generated source reference
> Facts in this note are generated from the Python AST and repository tests, at the commit in [[Reference/_generated|Generated Reference Provenance]]. Purpose and change guidance are conservative inferences from those facts. Regenerate with `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_generate.py`; do not hand-edit generated sections.

Up: [[Reference/Modules/learnloop/teacher/_package|learnloop.teacher]] · Root: [[Module Catalog]] · Jump to [[#Public API|API]], [[#Who imports or calls it|callers]], [[#Tests that define behavior|tests]], or [[#Modification guidance|change guidance]].

## Why this module exists

`learnloop.teacher.delayed_generated` exists within [[Reference/Modules/learnloop/teacher/_package|learnloop.teacher]] to own the behavior summarized by its module contract: A lesson's delayed retention check, generated.

The authoritative system-level explanation remains in [[Architecture Overview]]; this note records where this source module participates rather than restating those concepts.

^module-purpose

## Source facts

| Fact | Value |
|---|---|
| Source | [src/learnloop/teacher/delayed_generated.py](../../../../../../src/learnloop/teacher/delayed_generated.py) |
| Source lines | 564 |
| Owning package | [[Reference/Modules/learnloop/teacher/_package|learnloop.teacher]] |
| Architecture layer | `domain` |
| Refactor status | `ACTIVE` |

## Public API

- `on(vault: Any) -> bool` ([source](../../../../../../src/learnloop/teacher/delayed_generated.py), line 100)
- `commit_at_landing(vault: Any, repository: Any, *, lesson_id: str, node_id: str, learning_object_id: str, draw: Mapping[str, Any], clock: Clock | None=None) -> None` ([source](../../../../../../src/learnloop/teacher/delayed_generated.py), line 115) — The node's retention commitment as it lands: the draw recorded, and a generated question's job queued at once (the author needs only the LO, so nothing waits for the close).
- `at_close(vault: Any, repository: Any, *, lesson_id: str, entries: Sequence[dict[str, Any]], exposure: 'Exposure | None', clock: Clock | None=None) -> list[str]` ([source](../../../../../../src/learnloop/teacher/delayed_generated.py), line 132) — The close's part (in its transaction): each retention entry of the receipt (``teacher.delayed.commit_checks``) gets its commitment and events.
- `class Exposure` ([source](../../../../../../src/learnloop/teacher/delayed_generated.py), line 180) — Everything the lesson displayed (its words, cited passages and recap), the lineage of the vault items it showed, and its own checks' questions and solutions.
- `inputs_fingerprint(payload: Mapping[str, Any], exposure: Exposure) -> dict[str, str]` ([source](../../../../../../src/learnloop/teacher/delayed_generated.py), line 207) — A versioned fingerprint of what a screen compared besides the lesson's own words: the candidate question (its sealed payload), the lineage of the items the lesson showed, its own checks' questions and solutions, the passage and probe material, and the items it could not read bac…
- `exposure_of(vault: Any, texts: Iterable[str], minted_items: Iterable[str], shown_items: Iterable[str], *, unrecoverable: Iterable[str]=(), source: str='', material: Iterable[str]=()) -> Exposure` ([source](../../../../../../src/learnloop/teacher/delayed_generated.py), line 227)
- `literal_objects(text: str) -> frozenset[str]` ([source](../../../../../../src/learnloop/teacher/delayed_generated.py), line 256) — The bracketed numeric objects a text names, without spaces.
- `screen(item: Any, exposure: Exposure) -> tuple[str | None, dict[str, Any]]` ([source](../../../../../../src/learnloop/teacher/delayed_generated.py), line 262) — The three gates, in order, then the stand-in's limits; ``(None, receipt)`` when the question passes, else the first refusing gate.
- `screen_and_commit(vault: Any, repository: Any, check: DelayedCheck, *, exposure: Exposure, due: str, dated_by: Any=None, clock: Clock | None=None) -> str` ([source](../../../../../../src/learnloop/teacher/delayed_generated.py), line 317) — Screen the admitted question, read from its seal (this screen is one of the sealed store's three readers); on a pass its Check once commitment and ``ready``, else the check is ``missing`` with the gate and the question stays sealed for good (only a ``ready`` check is ever served…
- `screen_at_serve(vault: Any, repository: Any, check: DelayedCheck, *, exposure: Exposure, turn: int, due: str, dated_by: Any=None, clock: Clock | None=None) -> str` ([source](../../../../../../src/learnloop/teacher/delayed_generated.py), line 333) — A check a partial receipt committed, screened when it is served (module docstring), in the caller's write transaction: ``exposure`` is everything its lesson displayed up to its latest turn ``turn``.
- `parse_key(dedupe_key: str) -> tuple[str, str, str] | None` ([source](../../../../../../src/learnloop/teacher/delayed_generated.py), line 457) — ``(lesson id, node id, purpose)`` from a ``lesson_delayed`` job's key.
- `refuse(vault: Any, repository: Any, job: Mapping[str, Any], reason: str, *, clock: Clock | None) -> None` ([source](../../../../../../src/learnloop/teacher/delayed_generated.py), line 475) — The job ended with no question (its runs exhausted, or a typed refusal): the check is ``missing``.
- `lesson_receipt(repository: Any, lesson_id: str) -> dict[str, Any] | None` ([source](../../../../../../src/learnloop/teacher/delayed_generated.py), line 491)
- `receipt_entry(repository: Any, lesson_id: str, node_id: str) -> dict[str, Any] | None` ([source](../../../../../../src/learnloop/teacher/delayed_generated.py), line 496) — The closed lesson's receipt entry for the node's retention check (its date), or None (still open).
- `deferred_commitment(repository: Any, lesson_id: str, node_id: str) -> dict[str, Any] | None` ([source](../../../../../../src/learnloop/teacher/delayed_generated.py), line 502) — The closed lesson's retention entry (its date) for a generated check whose question was written and that no screen has decided, else None.
- `partial_commitment(repository: Any, lesson_id: str, node_id: str) -> dict[str, Any] | None` ([source](../../../../../../src/learnloop/teacher/delayed_generated.py), line 522) — The node's retention entry (its date) when a partial receipt committed its check, else None: such a check is screened when it is served, never when its question is written or its lesson closes.
- `closed_exposure(vault: Any, receipt: Any) -> Exposure` ([source](../../../../../../src/learnloop/teacher/delayed_generated.py), line 532) — The closed lesson's screen inputs, as its close kept them on the receipt (never re-read from its journal).
- `closed_entry(repository: Any, lesson_id: str, node_id: str) -> tuple[Any, dict[str, Any] | None]` ([source](../../../../../../src/learnloop/teacher/delayed_generated.py), line 547) — The closed lesson's receipt and the node's retention entry, or (None, None) while the lesson is open.

### Module constants

- `SCREEN_VERSION` ([src/learnloop/teacher/delayed_generated.py](../../../../../../src/learnloop/teacher/delayed_generated.py), line 85)
- `ADMISSION_VERSION` ([src/learnloop/teacher/delayed_generated.py](../../../../../../src/learnloop/teacher/delayed_generated.py), line 87)
- `REVEAL_JUDGE` ([src/learnloop/teacher/delayed_generated.py](../../../../../../src/learnloop/teacher/delayed_generated.py), line 89)
- `DECISION` ([src/learnloop/teacher/delayed_generated.py](../../../../../../src/learnloop/teacher/delayed_generated.py), line 92)
- `CHECK_MODE` ([src/learnloop/teacher/delayed_generated.py](../../../../../../src/learnloop/teacher/delayed_generated.py), line 96)
- `CHECK_ATTEMPT_TYPES` ([src/learnloop/teacher/delayed_generated.py](../../../../../../src/learnloop/teacher/delayed_generated.py), line 97)
- `FROM_JOURNAL` ([src/learnloop/teacher/delayed_generated.py](../../../../../../src/learnloop/teacher/delayed_generated.py), line 198)
- `FROM_CLOSE` ([src/learnloop/teacher/delayed_generated.py](../../../../../../src/learnloop/teacher/delayed_generated.py), line 200)
- `FROM_CLOSE_RECEIPT` ([src/learnloop/teacher/delayed_generated.py](../../../../../../src/learnloop/teacher/delayed_generated.py), line 202)
- `INPUTS_FINGERPRINT_VERSION` ([src/learnloop/teacher/delayed_generated.py](../../../../../../src/learnloop/teacher/delayed_generated.py), line 204)
- `UNRECOVERABLE_GATE` ([src/learnloop/teacher/delayed_generated.py](../../../../../../src/learnloop/teacher/delayed_generated.py), line 248)
- `UNCERTAIN` ([src/learnloop/teacher/delayed_generated.py](../../../../../../src/learnloop/teacher/delayed_generated.py), line 250)
- `UNCERTAIN_GATE` ([src/learnloop/teacher/delayed_generated.py](../../../../../../src/learnloop/teacher/delayed_generated.py), line 251)
- `_LITERAL_OBJECT` ([src/learnloop/teacher/delayed_generated.py](../../../../../../src/learnloop/teacher/delayed_generated.py), line 253)

### Explicit exports

`__all__` declares:

- `ADMISSION_VERSION`
- `ADMITTED`
- `ANSWERED`
- `BEING_WRITTEN`
- `CHECK_ATTEMPT_TYPES`
- `CHECK_MODE`
- `COMMITTED`
- `DECISION`
- `DRAW_VERSION`
- `DelayedCheck`
- `EXPOSED`
- `Exposure`
- `FROM_CLOSE`
- `FROM_CLOSE_RECEIPT`
- `FROM_JOURNAL`
- `INPUTS_FINGERPRINT_VERSION`
- `GENERATED`
- `MISSING`
- `PURPOSE`
- `READY`
- `REVEAL_JUDGE`
- `SCREEN_VERSION`
- `SERVED`
- `STATES`
- `VAULT`
- `VAULT_SHARE`
- `at_close`
- `check_of`
- `checks`
- `closed_entry`
- `closed_exposure`
- `commit_at_landing`
- `deferred_commitment`
- `exposure_of`
- `inputs_fingerprint`
- `lesson_receipt`
- `on`
- `parse_key`
- `partial_commitment`
- `past`
- `receipt_entry`
- `refuse`
- `screen`
- `screen_and_commit`
- `screen_at_serve`
- `source_draw`
- `state`
- `write_event`

## Internal implementation anchors

- `_write(repository: Any, vault: Any, **event: Any) -> bool` ([source](../../../../../../src/learnloop/teacher/delayed_generated.py), line 106)
- `_answer_text(value: Any) -> str` ([source](../../../../../../src/learnloop/teacher/delayed_generated.py), line 241)
- `_screen_and_commit(vault: Any, repository: Any, check: DelayedCheck, *, exposure: Exposure, due: str, dated_by: Any, clock: Clock | None, at_turn: int | None=None) -> str` ([source](../../../../../../src/learnloop/teacher/delayed_generated.py), line 348)
- `_record_screen_end(vault: Any, repository: Any, check: DelayedCheck, gate: str, receipt: Mapping[str, Any], *, event: str, turn_read: int | None) -> None` ([source](../../../../../../src/learnloop/teacher/delayed_generated.py), line 417) — The record of a screen's refusal (``attempts.check_end_records``), in the end's transaction, at the end event's instant: the gate, the turn the screen read (at serve, the turn its screens row keeps; at the close, the lesson's latest turn as the screen ran, before the close's own…
- `_receipt_entry(repository: Any, lesson_id: str, node_id: str) -> dict[str, Any] | None` ([source](../../../../../../src/learnloop/teacher/delayed_generated.py), line 466)

## Who imports or calls it

> [!note] Static evidence boundary
> “Calls” below means a direct call through a statically imported name that the AST can resolve. Registry, entry-point, reflection, and string-based dispatch can add runtime consumers.

- [[Reference/Modules/learnloop/followup_run/jobs|learnloop.followup_run.jobs]] — imports `module`; statically calls `on`, `refuse`
- [[Reference/Modules/learnloop/followup_run/lesson_delayed|learnloop.followup_run.lesson_delayed]] — imports `module`; statically calls `check_of`, `closed_entry`, `closed_exposure`, `deferred_commitment`, `parse_key`, `partial_commitment`, `past`, `refuse`, `screen_and_commit`, `write_event`
- [[Reference/Modules/learnloop/teacher/delayed_drain|learnloop.teacher.delayed_drain]] — imports `module`; statically calls `closed_entry`, `closed_exposure`, `deferred_commitment`, `partial_commitment`, `screen_and_commit`, `screen_at_serve`
- [[Reference/Modules/learnloop/teacher/displays|learnloop.teacher.displays]] — imports `module`; statically calls `exposure_of`
- [[Reference/Modules/learnloop/teacher/service|learnloop.teacher.service]] — imports `module`; statically calls `at_close`, `check_of`, `checks`, `commit_at_landing`, `exposure_of`, `on`, `source_draw`

## Dependencies

### LearnLoop dependencies

- [[Reference/Modules/learnloop/algorithm_versions|learnloop.algorithm_versions]] — imports `delayed_generated_on`, `open_lessons_on`; calls `delayed_generated_on`, `open_lessons_on`
- [[Reference/Modules/learnloop/attempts/check_end_records|learnloop.attempts.check_end_records]] — imports `module`; calls `quietly`, `screen_end`
- [[Reference/Modules/learnloop/clock|learnloop.clock]] — imports `Clock`, `utc_now_iso`; calls `utc_now_iso`
- [[Reference/Modules/learnloop/curriculum/commitments|learnloop.curriculum.commitments]] — imports `module`; calls `create_commitment`
- [[Reference/Modules/learnloop/db/stores/lesson_delayed_sealed|learnloop.db.stores.lesson_delayed_sealed]] — imports `module`; calls `sealed_content`
- [[Reference/Modules/learnloop/db/stores/lessons|learnloop.db.stores.lessons]] — imports `module`; calls `insert_delayed_screen`, `lesson`, `partial_receipts`, `receipt`
- [[Reference/Modules/learnloop/delayed_checks|learnloop.delayed_checks]] — imports `lineage`; calls `lineage`
- [[Reference/Modules/learnloop/followup_serve/queue|learnloop.followup_serve.queue]] — imports `module`; calls `delayed_job`, `enqueue_lesson_delayed`
- [[Reference/Modules/learnloop/scheduling/lesson_delayed|learnloop.scheduling.lesson_delayed]] — imports `ADMITTED`, `ANSWERED`, `BEING_WRITTEN`, `COMMITTED`, `DelayedCheck`, `EXPOSED`, `GENERATED`, `MISSING`, `PURPOSE`, `READY`, `SERVED`, `STATES`, `VAULT`, `check_of`, `checks`, `past`, `state`, `write_end`, `write_event`; calls `check_of`, `state`, `write_end`, `write_event`
- [[Reference/Modules/learnloop/serve_eligibility|learnloop.serve_eligibility]] — imports `AUTO_PRIME_REVEAL_THRESHOLD`
- [[Reference/Modules/learnloop/teacher/delayed|learnloop.teacher.delayed]] — imports `DEPTH_PRESET`, `VIA`, `question_overlap`; calls `question_overlap`
- [[Reference/Modules/learnloop/teacher/delayed_draw|learnloop.teacher.delayed_draw]] — imports `DRAW_VERSION`, `VAULT_SHARE`, `source_draw`
- [[Reference/Modules/learnloop/tutor/tutor_qa|learnloop.tutor.tutor_qa]] — imports `span_answer_measurable`, `span_answer_overlap`, `span_leaks_expected`; calls `span_answer_measurable`, `span_answer_overlap`, `span_leaks_expected`
- [[Reference/Modules/learnloop/vault/models|learnloop.vault.models]] — imports `PracticeItem`

### Platform and third-party dependencies

- Standard library: `__future__`, `collections`, `dataclasses`, `hashlib`, `json`, `re`, `typing`
- Third party: none imported directly

## Larger workflow participation

Use this module in context through:

- [[Initialize a Vault]]
- [[Start a Learning Cycle]]

Static participation evidence comes from [[Reference/Modules/learnloop/followup_run/jobs|learnloop.followup_run.jobs]], [[Reference/Modules/learnloop/followup_run/lesson_delayed|learnloop.followup_run.lesson_delayed]], [[Reference/Modules/learnloop/teacher/delayed_drain|learnloop.teacher.delayed_drain]], [[Reference/Modules/learnloop/teacher/displays|learnloop.teacher.displays]], [[Reference/Modules/learnloop/teacher/service|learnloop.teacher.service]].

The workflow notes own end-to-end sequencing; this reference owns only the module-level source map, contracts, and change surface.

## Tests that define behavior

- [tests/test_check_end_records.py](../../../../../../tests/test_check_end_records.py) — direct import
  - `test_the_rule_codes_the_classes_read_are_the_writers_own`
- [tests/test_check_end_screen_records.py](../../../../../../tests/test_check_end_screen_records.py) — direct import
  - `test_a_passage_placed_after_the_displayed_texts_can_make_a_later_journal_pass`
  - `test_a_refusal_after_a_pass_on_other_inputs_cannot_tell_the_lesson_from_them`
  - `test_an_unmeasurable_key_is_refused_on_an_empty_journal`
  - `test_the_fingerprint_moves_with_every_non_transcript_input_and_never_with_the_lessons_words`
  - `test_the_screens_refusal_is_monotone_when_every_input_only_grows_and_its_texts_only_append`
- [tests/test_modelling_findings_reveal_screen.py](../../../../../../tests/test_modelling_findings_reveal_screen.py) — direct import
  - `test_16_a_long_one_word_key_the_lesson_never_showed_passes_the_screen`
  - `test_16_the_screen_refuses_a_check_whose_short_key_the_lesson_displayed`
- [tests/test_teacher_te6_delayed_generated.py](../../../../../../tests/test_teacher_te6_delayed_generated.py) — direct import
  - `test_a_generated_check_is_committed_at_landing_written_screened_at_close_and_ready`
- [tests/test_teacher_te6_job_handoffs.py](../../../../../../tests/test_teacher_te6_job_handoffs.py) — direct import
  - `test_an_admitted_question_left_unscreened_is_screened_without_another_author_call`
- [tests/test_teacher_te6_retry_and_exposure.py](../../../../../../tests/test_teacher_te6_retry_and_exposure.py) — direct import
  - `test_a_retry_that_read_the_check_before_the_close_never_screens_it_again`
- [tests/test_teacher_te8a_serve_screen.py](../../../../../../tests/test_teacher_te8a_serve_screen.py) — direct import
  - `test_a_served_probes_recorded_question_never_stands_in_for_its_solution_and_lineage`
  - `test_below_the_tag_a_written_question_whose_job_runs_after_its_date_is_missing`

## Modification guidance

- Make changes here when the responsibility remains delayed generated within learnloop.teacher; otherwise move the behavior to its owning boundary.
- Run the directly importing tests below, then the architecture/import-linter checks when imports or public ownership change.
- Treat `__all__` as an intentional compatibility surface and update consumers and documentation when it changes.

### Regeneration and review checklist

1. Modify [src/learnloop/teacher/delayed_generated.py](../../../../../../src/learnloop/teacher/delayed_generated.py) and its owning tests.
2. Regenerate [[Module Catalog]] so imports, symbols, source provenance, and test anchors remain current.
3. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_validate.py`.
4. If ownership or workflow behavior changed, update the linked canonical concept or workflow note—not a duplicate explanation here.
