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

`learnloop.teacher.delayed_generated` exists within [[Reference/Modules/learnloop/teacher/_package|learnloop.teacher]] to own the behavior summarized by its module contract: Teacher v2 TE6: a lesson's delayed retention check, generated (spec_teacher_v2 §7.2-§7.3; owner 2026-11-20).

The authoritative system-level explanation remains in [[Architecture Overview]]; this note records where this source module participates rather than restating those concepts.

^module-purpose

## Source facts

| Fact | Value |
|---|---|
| Source | [src/learnloop/teacher/delayed_generated.py](../../../../../../src/learnloop/teacher/delayed_generated.py) |
| Source lines | 449 |
| Owning package | [[Reference/Modules/learnloop/teacher/_package|learnloop.teacher]] |
| Architecture layer | `domain` |
| Refactor status | `ACTIVE` |

## Public API

- `on(vault: Any) -> bool` ([source](../../../../../../src/learnloop/teacher/delayed_generated.py), line 85)
- `commit_at_landing(vault: Any, repository: Any, *, lesson_id: str, node_id: str, learning_object_id: str, draw: Mapping[str, Any], clock: Clock | None=None) -> None` ([source](../../../../../../src/learnloop/teacher/delayed_generated.py), line 100) — The node's retention commitment as it lands: the draw recorded, and a generated question's job queued at once (the author needs only the LO, so nothing waits for the close).
- `at_close(vault: Any, repository: Any, *, lesson_id: str, entries: Sequence[dict[str, Any]], exposure: 'Exposure', clock: Clock | None=None, screened_until: str | None=None) -> list[str]` ([source](../../../../../../src/learnloop/teacher/delayed_generated.py), line 117) — The close's part (in its transaction): each retention entry of the receipt (``teacher.delayed.commit_checks``) gets its commitment and events.
- `class Exposure` ([source](../../../../../../src/learnloop/teacher/delayed_generated.py), line 169) — Everything the lesson displayed (its words, cited passages and recap), the lineage of the vault items it showed, and its own checks' questions and solutions.
- `exposure_of(vault: Any, texts: Iterable[str], minted_items: Iterable[str], shown_items: Iterable[str]) -> Exposure` ([source](../../../../../../src/learnloop/teacher/delayed_generated.py), line 179)
- `literal_objects(text: str) -> frozenset[str]` ([source](../../../../../../src/learnloop/teacher/delayed_generated.py), line 203) — The bracketed numeric objects a text names, without spaces.
- `screen(item: Any, exposure: Exposure) -> tuple[str | None, dict[str, Any]]` ([source](../../../../../../src/learnloop/teacher/delayed_generated.py), line 209) — The three gates, in order, then the stand-in's limits; ``(None, receipt)`` when the question passes, else the first refusing gate.
- `screen_and_commit(vault: Any, repository: Any, check: DelayedCheck, *, exposure: Exposure, due: str, dated_by: Any=None, clock: Clock | None=None, screened_until: str | None=None, snapshot_seq: int | None=None) -> str` ([source](../../../../../../src/learnloop/teacher/delayed_generated.py), line 262) — Screen the admitted question, read from its seal (this screen is one of the sealed store's three readers); on a pass its Check once commitment and ``ready``, else the check is ``missing`` with the gate and the question stays sealed for good (only a ``ready`` check is ever served…
- `expose_if_given_away(vault: Any, repository: Any, check: DelayedCheck, *, exposure: Exposure, reason: str, clock: Clock | None=None) -> bool` ([source](../../../../../../src/learnloop/teacher/delayed_generated.py), line 307) — Teacher v2 TE8a: a ready, unanswered generated check screened again against what its lesson has displayed since (the lesson stayed open after the partial receipt that committed it); one the lesson has given away is recorded ``exposed`` with ``reason`` (TE6's terminal state: neve…
- `parse_key(dedupe_key: str) -> tuple[str, str, str] | None` ([source](../../../../../../src/learnloop/teacher/delayed_generated.py), line 379) — ``(lesson id, node id, purpose)`` from a ``lesson_delayed`` job's key.
- `refuse(vault: Any, repository: Any, job: Mapping[str, Any], reason: str, *, clock: Clock | None) -> None` ([source](../../../../../../src/learnloop/teacher/delayed_generated.py), line 397) — The job ended with no question (its runs exhausted, or a typed refusal): the check is ``missing``.
- `lesson_receipt(repository: Any, lesson_id: str) -> dict[str, Any] | None` ([source](../../../../../../src/learnloop/teacher/delayed_generated.py), line 413)
- `receipt_entry(repository: Any, lesson_id: str, node_id: str) -> dict[str, Any] | None` ([source](../../../../../../src/learnloop/teacher/delayed_generated.py), line 418) — The closed lesson's receipt entry for the node's retention check (its date), or None (still open).
- `partial_entry(repository: Any, lesson_id: str, node_id: str) -> tuple[dict[str, Any], dict[str, Any]] | None` ([source](../../../../../../src/learnloop/teacher/delayed_generated.py), line 424) — Teacher v2 TE8a: for an open lesson's node whose retention check a partial receipt committed, the newest partial receipt with screen inputs (``delayed_screen``) and the node's entry with ``snapshot_seq``: the lesson's last turn those inputs saw (:func:`screen_and_commit` screens…

### Module constants

- `SCREEN_VERSION` ([src/learnloop/teacher/delayed_generated.py](../../../../../../src/learnloop/teacher/delayed_generated.py), line 71)
- `ADMISSION_VERSION` ([src/learnloop/teacher/delayed_generated.py](../../../../../../src/learnloop/teacher/delayed_generated.py), line 73)
- `REVEAL_JUDGE` ([src/learnloop/teacher/delayed_generated.py](../../../../../../src/learnloop/teacher/delayed_generated.py), line 75)
- `DECISION` ([src/learnloop/teacher/delayed_generated.py](../../../../../../src/learnloop/teacher/delayed_generated.py), line 77)
- `CHECK_MODE` ([src/learnloop/teacher/delayed_generated.py](../../../../../../src/learnloop/teacher/delayed_generated.py), line 81)
- `CHECK_ATTEMPT_TYPES` ([src/learnloop/teacher/delayed_generated.py](../../../../../../src/learnloop/teacher/delayed_generated.py), line 82)
- `UNCERTAIN` ([src/learnloop/teacher/delayed_generated.py](../../../../../../src/learnloop/teacher/delayed_generated.py), line 197)
- `UNCERTAIN_GATE` ([src/learnloop/teacher/delayed_generated.py](../../../../../../src/learnloop/teacher/delayed_generated.py), line 198)
- `_LITERAL_OBJECT` ([src/learnloop/teacher/delayed_generated.py](../../../../../../src/learnloop/teacher/delayed_generated.py), line 200)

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
- `GENERATED`
- `MISSING`
- `PURPOSE`
- `READY`
- `REVEAL_JUDGE`
- `SCREEN_VERSION`
- `STATES`
- `VAULT`
- `VAULT_SHARE`
- `at_close`
- `check_of`
- `checks`
- `commit_at_landing`
- `expose_if_given_away`
- `exposure_of`
- `lesson_receipt`
- `on`
- `parse_key`
- `partial_entry`
- `past`
- `receipt_entry`
- `refuse`
- `screen`
- `screen_and_commit`
- `source_draw`
- `state`
- `write_event`

## Internal implementation anchors

- `_write(repository: Any, vault: Any, **event: Any) -> bool` ([source](../../../../../../src/learnloop/teacher/delayed_generated.py), line 91)
- `_answer_text(value: Any) -> str` ([source](../../../../../../src/learnloop/teacher/delayed_generated.py), line 190)
- `_shown_since(repository: Any, lesson_id: str, seq: int) -> bool` ([source](../../../../../../src/learnloop/teacher/delayed_generated.py), line 292) — Whether the lesson is closed, or has a turn after ``seq`` (it may have shown something the inputs never saw).
- `_screened(screened_until: str | None) -> dict[str, str]` ([source](../../../../../../src/learnloop/teacher/delayed_generated.py), line 301) — The ``ready`` event's record of a screen made while the lesson stayed open (TE8a); {} otherwise.
- `_screen_and_commit(vault: Any, repository: Any, check: DelayedCheck, *, exposure: Exposure, due: str, dated_by: Any, clock: Clock | None, screened_until: str | None=None, rescreen_reason: str | None=None) -> str` ([source](../../../../../../src/learnloop/teacher/delayed_generated.py), line 322)
- `_receipt_entry(repository: Any, lesson_id: str, node_id: str) -> dict[str, Any] | None` ([source](../../../../../../src/learnloop/teacher/delayed_generated.py), line 388)

## Who imports or calls it

> [!note] Static evidence boundary
> “Calls” below means a direct call through a statically imported name that the AST can resolve. Registry, entry-point, reflection, and string-based dispatch can add runtime consumers.

- [[Reference/Modules/learnloop/followup_run/jobs|learnloop.followup_run.jobs]] — imports `module`; statically calls `on`, `refuse`
- [[Reference/Modules/learnloop/followup_run/lesson_delayed|learnloop.followup_run.lesson_delayed]] — imports `module`; statically calls `check_of`, `exposure_of`, `lesson_receipt`, `parse_key`, `partial_entry`, `past`, `receipt_entry`, `refuse`, `screen_and_commit`, `write_event`
- [[Reference/Modules/learnloop/teacher/service|learnloop.teacher.service]] — imports `module`; statically calls `at_close`, `check_of`, `checks`, `commit_at_landing`, `expose_if_given_away`, `exposure_of`, `on`, `screen_and_commit`, `source_draw`, `write_event`

## Dependencies

### LearnLoop dependencies

- [[Reference/Modules/learnloop/algorithm_versions|learnloop.algorithm_versions]] — imports `delayed_generated_on`; calls `delayed_generated_on`
- [[Reference/Modules/learnloop/clock|learnloop.clock]] — imports `Clock`, `utc_now_iso`; calls `utc_now_iso`
- [[Reference/Modules/learnloop/curriculum/commitments|learnloop.curriculum.commitments]] — imports `module`; calls `create_commitment`
- [[Reference/Modules/learnloop/db/stores/lesson_delayed_sealed|learnloop.db.stores.lesson_delayed_sealed]] — imports `module`; calls `sealed_content`
- [[Reference/Modules/learnloop/db/stores/lessons|learnloop.db.stores.lessons]] — imports `module`; calls `lesson`, `partial_receipts`, `receipt`
- [[Reference/Modules/learnloop/delayed_checks|learnloop.delayed_checks]] — imports `lineage`; calls `lineage`
- [[Reference/Modules/learnloop/followup_serve/queue|learnloop.followup_serve.queue]] — imports `module`; calls `delayed_job`, `enqueue_lesson_delayed`
- [[Reference/Modules/learnloop/scheduling/lesson_delayed|learnloop.scheduling.lesson_delayed]] — imports `ADMITTED`, `ANSWERED`, `BEING_WRITTEN`, `COMMITTED`, `DelayedCheck`, `EXPOSED`, `GENERATED`, `MISSING`, `PURPOSE`, `READY`, `STATES`, `VAULT`, `check_of`, `checks`, `past`, `state`, `write_event`; calls `check_of`, `state`, `write_event`
- [[Reference/Modules/learnloop/serve_eligibility|learnloop.serve_eligibility]] — imports `AUTO_PRIME_REVEAL_THRESHOLD`
- [[Reference/Modules/learnloop/teacher/delayed|learnloop.teacher.delayed]] — imports `DEPTH_PRESET`, `VIA`, `question_overlap`; calls `question_overlap`
- [[Reference/Modules/learnloop/teacher/delayed_draw|learnloop.teacher.delayed_draw]] — imports `DRAW_VERSION`, `VAULT_SHARE`, `source_draw`
- [[Reference/Modules/learnloop/tutor/tutor_qa|learnloop.tutor.tutor_qa]] — imports `span_answer_measurable`, `span_answer_overlap`, `span_leaks_expected`; calls `span_answer_measurable`, `span_answer_overlap`, `span_leaks_expected`
- [[Reference/Modules/learnloop/vault/models|learnloop.vault.models]] — imports `PracticeItem`

### Platform and third-party dependencies

- Standard library: `__future__`, `collections`, `dataclasses`, `json`, `re`, `typing`
- Third party: none imported directly

## Larger workflow participation

Use this module in context through:

- [[Initialize a Vault]]
- [[Start a Learning Cycle]]

Static participation evidence comes from [[Reference/Modules/learnloop/followup_run/jobs|learnloop.followup_run.jobs]], [[Reference/Modules/learnloop/followup_run/lesson_delayed|learnloop.followup_run.lesson_delayed]], [[Reference/Modules/learnloop/teacher/service|learnloop.teacher.service]].

The workflow notes own end-to-end sequencing; this reference owns only the module-level source map, contracts, and change surface.

## Tests that define behavior

- [tests/test_teacher_te6_delayed_generated.py](../../../../../../tests/test_teacher_te6_delayed_generated.py) — direct import
  - `test_a_generated_check_is_committed_at_landing_written_screened_at_close_and_ready`
- [tests/test_teacher_te6_job_handoffs.py](../../../../../../tests/test_teacher_te6_job_handoffs.py) — direct import
  - `test_an_admitted_question_left_unscreened_is_screened_without_another_author_call`
- [tests/test_teacher_te6_retry_and_exposure.py](../../../../../../tests/test_teacher_te6_retry_and_exposure.py) — direct import
  - `test_a_retry_that_read_the_check_before_the_close_never_screens_it_again`
- [tests/test_teacher_te8a_sittings.py](../../../../../../tests/test_teacher_te8a_sittings.py) — direct import
  - `test_a_display_of_the_checks_own_answer_still_withdraws_it`
  - `test_settlement_builds_exposure_once_per_journal_sequence_and_not_for_terminal_checks`

## Modification guidance

- Make changes here when the responsibility remains delayed generated within learnloop.teacher; otherwise move the behavior to its owning boundary.
- Run the directly importing tests below, then the architecture/import-linter checks when imports or public ownership change.
- Treat `__all__` as an intentional compatibility surface and update consumers and documentation when it changes.

### Regeneration and review checklist

1. Modify [src/learnloop/teacher/delayed_generated.py](../../../../../../src/learnloop/teacher/delayed_generated.py) and its owning tests.
2. Regenerate [[Module Catalog]] so imports, symbols, source provenance, and test anchors remain current.
3. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_validate.py`.
4. If ownership or workflow behavior changed, update the linked canonical concept or workflow note—not a duplicate explanation here.
