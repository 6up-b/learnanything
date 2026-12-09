---
title: "learnloop.db.stores.lesson_inputs"
type: "module-reference"
status: "current"
refactor_status: "ACTIVE"
version: "1.0.0"
source_path: "src/learnloop/db/stores/lesson_inputs.py"
source_paths:
  - "src/learnloop/db/stores/lesson_inputs.py"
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
  - "learnloop.db.stores.lesson_inputs module"
  - "src/learnloop/db/stores/lesson_inputs.py"
tags:
  - "docs/module"
  - "architecture/reference"
  - "refactor/active"
  - "layer/infrastructure"
  - "package/learnloop-db-stores"
---

# `learnloop.db.stores.lesson_inputs`

> [!info] Generated source reference
> Facts in this note are generated from the Python AST and repository tests, at the commit in [[Reference/_generated|Generated Reference Provenance]]. Purpose and change guidance are conservative inferences from those facts. Regenerate with `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_generate.py`; do not hand-edit generated sections.

Up: [[Reference/Modules/learnloop/db/stores/_package|learnloop.db.stores]] · Root: [[Module Catalog]] · Jump to [[#Public API|API]], [[#Who imports or calls it|callers]], [[#Tests that define behavior|tests]], or [[#Modification guidance|change guidance]].

## Why this module exists

`learnloop.db.stores.lesson_inputs` exists within [[Reference/Modules/learnloop/db/stores/_package|learnloop.db.stores]] to own the behavior summarized by its module contract: Lesson steps LS3 persistence (migration 283; spec_lesson_steps_background_v1 §5): the lesson outbox.

The authoritative system-level explanation remains in [[State and Persistence]], [[Architecture Overview]]; this note records where this source module participates rather than restating those concepts.

^module-purpose

## Source facts

| Fact | Value |
|---|---|
| Source | [src/learnloop/db/stores/lesson_inputs.py](../../../../../../../src/learnloop/db/stores/lesson_inputs.py) |
| Source lines | 123 |
| Owning package | [[Reference/Modules/learnloop/db/stores/_package|learnloop.db.stores]] |
| Architecture layer | `infrastructure` |
| Refactor status | `ACTIVE` |

## Public API

- `tables_present(connection: sqlite3.Connection) -> bool` ([source](../../../../../../../src/learnloop/db/stores/lesson_inputs.py), line 31)
- `get(connection: sqlite3.Connection, request_id: str) -> dict[str, Any] | None` ([source](../../../../../../../src/learnloop/db/stores/lesson_inputs.py), line 44)
- `insert(connection: sqlite3.Connection, *, request_id: str, lesson_id: str, action: str, ref: Mapping[str, Any], based_on_seq: int | None, replaces: str | None, payload: Mapping[str, Any] | None, input_hash: str, admitted_by: str, created_at: str) -> None` ([source](../../../../../../../src/learnloop/db/stores/lesson_inputs.py), line 50)
- `readmit(connection: sqlite3.Connection, request_id: str, *, admitted_by: str) -> bool` ([source](../../../../../../../src/learnloop/db/stores/lesson_inputs.py), line 60) — A resend of a ``pending`` row under its own id: the run now working on it.
- `resolve(connection: sqlite3.Connection, request_id: str, *, state: str, result_turn_id: str | None, disposition: str | None, resolved_at: str) -> bool` ([source](../../../../../../../src/learnloop/db/stores/lesson_inputs.py), line 68) — A ``pending`` row's one terminal state (False: the row is not pending, so nothing changed).
- `release_payload(connection: sqlite3.Connection, request_id: str) -> bool` ([source](../../../../../../../src/learnloop/db/stores/lesson_inputs.py), line 82) — Release a ``returned`` row's words (the learner's discard, or its journaled replacement).
- `pending_of_lesson(connection: sqlite3.Connection, lesson_id: str) -> list[dict[str, Any]]` ([source](../../../../../../../src/learnloop/db/stores/lesson_inputs.py), line 92)
- `unresolved(connection: sqlite3.Connection, *, lesson_id: str | None=None) -> list[dict[str, Any]]` ([source](../../../../../../../src/learnloop/db/stores/lesson_inputs.py), line 99) — Inputs whose words are still the learner's to act on: every ``pending`` row and every ``returned`` row that keeps its words, oldest first; one lesson's, or the vault's.
- `many(connection: sqlite3.Connection, request_ids: Sequence[str]) -> dict[str, dict[str, Any]]` ([source](../../../../../../../src/learnloop/db/stores/lesson_inputs.py), line 112)

### Module constants

- `PENDING` ([src/learnloop/db/stores/lesson_inputs.py](../../../../../../../src/learnloop/db/stores/lesson_inputs.py), line 16)
- `JOURNALED` ([src/learnloop/db/stores/lesson_inputs.py](../../../../../../../src/learnloop/db/stores/lesson_inputs.py), line 17)
- `DONE` ([src/learnloop/db/stores/lesson_inputs.py](../../../../../../../src/learnloop/db/stores/lesson_inputs.py), line 18)
- `SETTLED` ([src/learnloop/db/stores/lesson_inputs.py](../../../../../../../src/learnloop/db/stores/lesson_inputs.py), line 19)
- `RETURNED` ([src/learnloop/db/stores/lesson_inputs.py](../../../../../../../src/learnloop/db/stores/lesson_inputs.py), line 20)
- `TERMINAL` ([src/learnloop/db/stores/lesson_inputs.py](../../../../../../../src/learnloop/db/stores/lesson_inputs.py), line 21)
- `RELEASING` ([src/learnloop/db/stores/lesson_inputs.py](../../../../../../../src/learnloop/db/stores/lesson_inputs.py), line 24)

### Explicit exports

`__all__` declares:

- `DONE`
- `JOURNALED`
- `PENDING`
- `RELEASING`
- `RETURNED`
- `SETTLED`
- `TERMINAL`
- `get`
- `insert`
- `many`
- `pending_of_lesson`
- `readmit`
- `release_payload`
- `resolve`
- `tables_present`
- `unresolved`

## Internal implementation anchors

- `_dumps(value: Any) -> str` ([source](../../../../../../../src/learnloop/db/stores/lesson_inputs.py), line 27)
- `_out(cursor: sqlite3.Cursor, row: Sequence[Any]) -> dict[str, Any]` ([source](../../../../../../../src/learnloop/db/stores/lesson_inputs.py), line 36)

## Who imports or calls it

> [!note] Static evidence boundary
> “Calls” below means a direct call through a statically imported name that the AST can resolve. Registry, entry-point, reflection, and string-based dispatch can add runtime consumers.

- [[Reference/Modules/learnloop/teacher/intake|learnloop.teacher.intake]] — imports `module`; statically calls `get`, `insert`, `many`, `readmit`, `release_payload`, `resolve`, `tables_present`, `unresolved`
- [[Reference/Modules/learnloop/teacher/service|learnloop.teacher.service]] — imports `module`; statically calls `get`, `pending_of_lesson`, `tables_present`

## Dependencies

### LearnLoop dependencies

No internal Python dependency was found by static analysis.

### Platform and third-party dependencies

- Standard library: `__future__`, `collections`, `json`, `sqlite3`, `typing`
- Third party: none imported directly

## Larger workflow participation

Use this module in context through:

- [[Inspect Persistent State]]
- [[Doctor Migrations and Recovery]]

Static participation evidence comes from [[Reference/Modules/learnloop/teacher/intake|learnloop.teacher.intake]], [[Reference/Modules/learnloop/teacher/service|learnloop.teacher.service]].

The workflow notes own end-to-end sequencing; this reference owns only the module-level source map, contracts, and change surface.

## Tests that define behavior

- [tests/lesson_steps_ls3_helpers.py](../../../../../../../tests/lesson_steps_ls3_helpers.py) — direct import
- [tests/test_lesson_inputs_migration.py](../../../../../../../tests/test_lesson_inputs_migration.py) — direct import
  - `test_a_row_is_pending_until_one_terminal_state_and_returned_rows_keep_their_words`
- [tests/test_lesson_steps_ls2_census.py](../../../../../../../tests/test_lesson_steps_ls2_census.py) — direct import
  - `test_ls2_8_every_outbox_write_happens_while_the_lesson_lock_is_held`
- [tests/test_lesson_steps_ls3.py](../../../../../../../tests/test_lesson_steps_ls3.py) — direct import
- [tests/test_lesson_steps_ls3_bindings.py](../../../../../../../tests/test_lesson_steps_ls3_bindings.py) — direct import
  - `test_a_replacement_releases_only_its_own_lessons_predecessor_even_unchecked`
- [tests/test_lesson_steps_ls4.py](../../../../../../../tests/test_lesson_steps_ls4.py) — direct import
  - `test_ls4_1_a_busy_capture_is_retried_within_its_window_and_only_then_reported_unsaved`
  - `test_ls4_5_a_grade_whose_capture_fails_is_not_reported_as_grading_unavailable`
  - `test_ls4_8_an_opening_killed_in_its_first_request_has_its_receipt_linked_to_the_minted_lesson`
  - `test_ls4_a_command_interrupted_in_its_resolution_is_settled_by_the_same_decision_under_another_id`
  - `test_ls4_a_command_written_before_its_offer_existed_is_not_settled_by_the_same_words_later`
  - `test_ls4_a_fence_refusal_names_an_input_that_never_journaled`
  - `test_ls4_a_fence_refusal_of_a_journaled_step_names_its_lesson_and_input_through_the_sidecar`
  - `test_ls4_a_fence_refusal_whose_retry_advice_cannot_be_read_keeps_its_input_state`
  - `test_ls4_a_pending_commands_started_work_reads_unknown_until_the_input_is_discarded`

## Modification guidance

- Change persistence mechanics or the owning table-family API here. Schema changes must include a migration, an explicit table role, and rebuild/compatibility review.
- Run the directly importing tests below, then the architecture/import-linter checks when imports or public ownership change.
- Treat `__all__` as an intentional compatibility surface and update consumers and documentation when it changes.

### Regeneration and review checklist

1. Modify [src/learnloop/db/stores/lesson_inputs.py](../../../../../../../src/learnloop/db/stores/lesson_inputs.py) and its owning tests.
2. Regenerate [[Module Catalog]] so imports, symbols, source provenance, and test anchors remain current.
3. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_validate.py`.
4. If ownership or workflow behavior changed, update the linked canonical concept or workflow note—not a duplicate explanation here.
