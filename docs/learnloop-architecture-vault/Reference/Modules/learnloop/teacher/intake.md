---
title: "learnloop.teacher.intake"
type: "module-reference"
status: "current"
refactor_status: "ACTIVE"
version: "1.0.0"
source_path: "src/learnloop/teacher/intake.py"
source_paths:
  - "src/learnloop/teacher/intake.py"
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
  - "learnloop.teacher.intake module"
  - "src/learnloop/teacher/intake.py"
tags:
  - "docs/module"
  - "architecture/reference"
  - "refactor/active"
  - "layer/domain"
  - "package/learnloop-teacher"
---

# `learnloop.teacher.intake`

> [!info] Generated source reference
> Facts in this note are generated from the Python AST and repository tests, at the commit in [[Reference/_generated|Generated Reference Provenance]]. Purpose and change guidance are conservative inferences from those facts. Regenerate with `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_generate.py`; do not hand-edit generated sections.

Up: [[Reference/Modules/learnloop/teacher/_package|learnloop.teacher]] · Root: [[Module Catalog]] · Jump to [[#Public API|API]], [[#Who imports or calls it|callers]], [[#Tests that define behavior|tests]], or [[#Modification guidance|change guidance]].

## Why this module exists

`learnloop.teacher.intake` exists within [[Reference/Modules/learnloop/teacher/_package|learnloop.teacher]] to own the behavior summarized by its module contract: Lesson steps LS3 (spec_lesson_steps_background_v1 §5): durable input, the lesson's outbox.

The authoritative system-level explanation remains in [[Architecture Overview]]; this note records where this source module participates rather than restating those concepts.

^module-purpose

## Source facts

| Fact | Value |
|---|---|
| Source | [src/learnloop/teacher/intake.py](../../../../../../src/learnloop/teacher/intake.py) |
| Source lines | 386 |
| Owning package | [[Reference/Modules/learnloop/teacher/_package|learnloop.teacher]] |
| Architecture layer | `domain` |
| Refactor status | `ACTIVE` |

## Public API

- `submission_key(lesson_id: str, ref: str) -> str` ([source](../../../../../../src/learnloop/teacher/intake.py), line 75)
- `class InputReused(ValueError)` ([source](../../../../../../src/learnloop/teacher/intake.py), line 96) — The request id was already used for another input (§5.5).
- `class ReplacementRefused(ValueError)` ([source](../../../../../../src/learnloop/teacher/intake.py), line 100) — ``replaces`` names no input these words may replace: another lesson's, another action's or another question's, or one already used.
- `class IntakeLost(RuntimeError)` ([source](../../../../../../src/learnloop/teacher/intake.py), line 105) — The input's row was no longer pending when its terminal state was written: the transaction rolls back.
- `split(action: str, payload: Mapping[str, Any]) -> tuple[dict[str, Any], dict[str, Any]]` ([source](../../../../../../src/learnloop/teacher/intake.py), line 109) — (the action's reference, its words) from what the client sent.
- `missing_binding(action: str, ref: Mapping[str, Any], based_on_seq: int | None) -> str | None` ([source](../../../../../../src/learnloop/teacher/intake.py), line 117) — The binding an input under a request id lacks (§5.2), or None.
- `input_hash(*, lesson_id: str | None, action: str, ref: Mapping[str, Any], based_on_seq: int | None, payload: Mapping[str, Any], replaces: str | None=None) -> str` ([source](../../../../../../src/learnloop/teacher/intake.py), line 127) — The input's identity (§5.1): lesson, action, reference, revision, words, and the input it replaces.
- `find(repository: Any, request_id: str) -> dict[str, Any] | None` ([source](../../../../../../src/learnloop/teacher/intake.py), line 138)
- `answer(row: Mapping[str, Any]) -> dict[str, Any]` ([source](../../../../../../src/learnloop/teacher/intake.py), line 145) — What the screen is told of an input: its id, its state and what it names.
- `refusal(row: Mapping[str, Any]) -> tuple[str, str]` ([source](../../../../../../src/learnloop/teacher/intake.py), line 152) — (error code, words) a ``returned`` input is answered with.
- `class Intake` ([source](../../../../../../src/learnloop/teacher/intake.py), line 161) — The handle a lesson step's sites write the input's terminal state through (§5.3).
  - `acknowledge(self, connection: Any, state: str, row_id: str | None, *, disposition: str | None=None) -> None` (line 172; public) — Inside the caller's transaction: the input's terminal state, naming ``row_id``.
  - `journaled(self, connection: Any, row_id: str) -> None` (line 184; public)
  - `settle(self, connection: Any, row_id: str | None) -> None` (line 187; public)
  - `done(self, connection: Any, row_id: str | None) -> None` (line 190; public)
  - `refuse(self, repository: Any, disposition: str) -> None` (line 193; public) — ``returned`` with ``disposition``, in its own transaction; the words stay (§5.4).
- `replacement_problem(connection: Any, replaces: str, *, lesson_id: str, action: str, ref: Mapping[str, Any]) -> str | None` ([source](../../../../../../src/learnloop/teacher/intake.py), line 200) — Why ``replaces`` cannot be replaced by an input of ``lesson_id``, ``action`` and ``ref`` (None: it can).
- `replace(connection: Any, request_id: str, *, lesson_id: str, action: str, clock: Clock | None) -> None` ([source](../../../../../../src/learnloop/teacher/intake.py), line 217) — A journaled replacement's predecessor: a returned one's words are released; one still pending (the learner sent edited words under a new id) is returned ``replaced`` and released, since its words were sent again.
- `resolve_other(connection: Any, request_id: str | None, state: str, row_id: str | None, *, disposition: str | None=None, clock: Clock | None=None) -> bool` ([source](../../../../../../src/learnloop/teacher/intake.py), line 231) — Inside the caller's transaction: another pending input's terminal state (the close's rule, §5.3).
- `admit(repository: Any, *, request_id: str, lesson_id: str, hash_lesson_id: str | None, action: str, ref: Mapping[str, Any], based_on_seq: int | None, replaces: str | None, payload: Mapping[str, Any], clock: Clock | None, run: str=RUN_ID) -> Intake | dict[str, Any]` ([source](../../../../../../src/learnloop/teacher/intake.py), line 242) — Under the lesson lock: the input's row, written before any work (§5.2).
- `reused_or_terminal(repository: Any, *, request_id: str, hash_lesson_id: str | None, action: str, ref: Mapping[str, Any], based_on_seq: int | None, payload: Mapping[str, Any], replaces: str | None=None) -> dict[str, Any] | None` ([source](../../../../../../src/learnloop/teacher/intake.py), line 273) — Before the lock: a terminal row of the same input (answered from at once, whatever step runs), or None.
- `pending_inputs(repository: Any, *, lesson_id: str | None=None, request_ids: Sequence[str]=()) -> dict[str, Any]` ([source](../../../../../../src/learnloop/teacher/intake.py), line 289) — ``lesson.pending_inputs`` (§5.5), model-free and read-only: every input whose words are still the learner's to act on (``pending``, or ``returned`` with its words), one lesson's or the vault's, each with whether its lesson exists (an opening that died before its lesson row) and…
- `release(repository: Any, request_id: str, *, clock: Clock | None=None) -> dict[str, Any]` ([source](../../../../../../src/learnloop/teacher/intake.py), line 357) — ``lesson.input_release`` (§5.4): the learner discards an input's words.

### Module constants

- `RUN_ID` ([src/learnloop/teacher/intake.py](../../../../../../src/learnloop/teacher/intake.py), line 41)
- `REFERENCE_KEYS` ([src/learnloop/teacher/intake.py](../../../../../../src/learnloop/teacher/intake.py), line 44)
- `WORD_KEYS` ([src/learnloop/teacher/intake.py](../../../../../../src/learnloop/teacher/intake.py), line 50)
- `REQUIRED_BINDINGS` ([src/learnloop/teacher/intake.py](../../../../../../src/learnloop/teacher/intake.py), line 61)
- `SUBMISSION_PURPOSE` ([src/learnloop/teacher/intake.py](../../../../../../src/learnloop/teacher/intake.py), line 70)
- `SUBMITTED_ACTIONS` ([src/learnloop/teacher/intake.py](../../../../../../src/learnloop/teacher/intake.py), line 72)
- `RETURNED_WORDS` ([src/learnloop/teacher/intake.py](../../../../../../src/learnloop/teacher/intake.py), line 80)
- `DISPOSITION_CODES` ([src/learnloop/teacher/intake.py](../../../../../../src/learnloop/teacher/intake.py), line 93)

### Explicit exports

`__all__` declares:

- `DONE`
- `JOURNALED`
- `PENDING`
- `REQUIRED_BINDINGS`
- `RETURNED`
- `RUN_ID`
- `SETTLED`
- `SUBMISSION_PURPOSE`
- `SUBMITTED_ACTIONS`
- `InputReused`
- `Intake`
- `IntakeLost`
- `ReplacementRefused`
- `admit`
- `answer`
- `find`
- `input_hash`
- `missing_binding`
- `pending_inputs`
- `refusal`
- `release`
- `replace`
- `replacement_problem`
- `resolve_other`
- `reused_or_terminal`
- `split`
- `submission_key`

## Internal implementation anchors

- `_outcome(repository: Any, row: Mapping[str, Any], *, exists: bool, working: str | None) -> dict[str, Any] | None` ([source](../../../../../../src/learnloop/teacher/intake.py), line 317) — LS4 (§8.3): what resending a pending input would meet, from the receipts its own work started: a typed command's retrieval or resolution (``input:<id>``) and an opening's plan before its lesson row (``opening:<lesson>``, under the lesson id minted for it).
- `_unknown(request_id: str) -> dict[str, Any]` ([source](../../../../../../src/learnloop/teacher/intake.py), line 332) — A request id the outbox never received (``state`` None): nothing of it reached the lesson.
- `_drop_own_submission(connection: Any, row: Mapping[str, Any]) -> None` ([source](../../../../../../src/learnloop/teacher/intake.py), line 338) — A discarded pending answer's saved submission goes with it, in the discard's transaction, only while the saved one is still this request's (a newer submission under the same question is kept).

## Who imports or calls it

> [!note] Static evidence boundary
> “Calls” below means a direct call through a statically imported name that the AST can resolve. Registry, entry-point, reflection, and string-based dispatch can add runtime consumers.

- [[Reference/Modules/learnloop/teacher/service|learnloop.teacher.service]] — imports `module`; statically calls `admit`, `answer`, `find`, `missing_binding`, `refusal`, `resolve_other`, `reused_or_terminal`, `split`, `submission_key`
- [[Reference/Modules/learnloop_sidecar/handlers/lesson|learnloop_sidecar.handlers.lesson]] — imports `module`; statically calls `pending_inputs`, `release`

## Dependencies

### LearnLoop dependencies

- [[Reference/Modules/learnloop/clock|learnloop.clock]] — imports `Clock`, `utc_now_iso`; calls `utc_now_iso`
- [[Reference/Modules/learnloop/db/stores/lesson_inputs|learnloop.db.stores.lesson_inputs]] — imports `module`; calls `get`, `insert`, `many`, `readmit`, `release_payload`, `resolve`, `tables_present`, `unresolved`
- [[Reference/Modules/learnloop/db/stores/lessons|learnloop.db.stores.lessons]] — imports `module`; calls `lesson`
- [[Reference/Modules/learnloop/db/stores/model_calls|learnloop.db.stores.model_calls]] — imports `delete_checkpoint`; calls `delete_checkpoint`
- [[Reference/Modules/learnloop/ids|learnloop.ids]] — imports `new_ulid`; calls `new_ulid`
- [[Reference/Modules/learnloop/teacher/paid_work|learnloop.teacher.paid_work]] — imports `module`; calls `continue_note`, `input_work`, `opening_work`
- [[Reference/Modules/learnloop/teacher/step_lock|learnloop.teacher.step_lock]] — imports `module`; calls `hold`, `running_step`

### Platform and third-party dependencies

- Standard library: `__future__`, `collections`, `dataclasses`, `hashlib`, `json`, `typing`
- Third party: none imported directly

## Larger workflow participation

Use this module in context through:

- [[Initialize a Vault]]
- [[Start a Learning Cycle]]

Static participation evidence comes from [[Reference/Modules/learnloop/teacher/service|learnloop.teacher.service]], [[Reference/Modules/learnloop_sidecar/handlers/lesson|learnloop_sidecar.handlers.lesson]].

The workflow notes own end-to-end sequencing; this reference owns only the module-level source map, contracts, and change surface.

## Tests that define behavior

- [tests/test_lesson_steps_ls2_census.py](../../../../../../tests/test_lesson_steps_ls2_census.py) — direct import
  - `test_ls2_8_every_outbox_write_happens_while_the_lesson_lock_is_held`
- [tests/test_lesson_steps_ls3.py](../../../../../../tests/test_lesson_steps_ls3.py) — direct import
  - `test_ls3_6_an_opening_killed_during_its_resolution_is_listed_vault_wide_and_resent_under_its_id`
  - `test_ls3_7_a_discard_waits_out_no_step_it_cannot_overlap`
  - `test_ls3_7_discarding_a_pending_input_returns_it_without_words`
  - `test_ls3_7_returned_words_survive_a_crash_and_reads_and_are_released_only_by_a_discard`
  - `test_pending_inputs_is_read_only`
- [tests/test_lesson_steps_ls3_bindings.py](../../../../../../tests/test_lesson_steps_ls3_bindings.py) — direct import
  - `test_a_replacement_releases_only_its_own_lessons_predecessor_even_unchecked`
  - `test_an_input_under_a_request_id_without_its_binding_is_refused_and_nothing_is_written`
  - `test_discarding_a_pending_answer_drops_its_saved_submission_only_while_it_is_still_that_requests`
- [tests/test_lesson_steps_ls4.py](../../../../../../tests/test_lesson_steps_ls4.py) — direct import
  - `test_ls4_8_an_opening_killed_in_its_first_request_has_its_receipt_linked_to_the_minted_lesson`
  - `test_ls4_a_command_interrupted_in_its_resolution_is_settled_by_the_same_decision_under_another_id`
  - `test_ls4_a_fence_refusal_whose_input_cannot_be_read_says_its_outcome_is_unknown`
  - `test_ls4_a_pending_commands_started_work_reads_unknown_until_the_input_is_discarded`
- [tests/test_lesson_steps_ls5.py](../../../../../../tests/test_lesson_steps_ls5.py) — direct import
  - `test_ls5_8_a_pending_inputs_retry_refused_unsettled_stays_pending_and_its_discard_releases_it`
- [tests/test_lesson_steps_ls6a_debts.py](../../../../../../tests/test_lesson_steps_ls6a_debts.py) — direct import
  - `test_an_admission_waits_for_a_boundary_caught_between_its_failed_attempt_and_its_debt`

## Modification guidance

- Make changes here when the responsibility remains intake within learnloop.teacher; otherwise move the behavior to its owning boundary.
- Run the directly importing tests below, then the architecture/import-linter checks when imports or public ownership change.
- Treat `__all__` as an intentional compatibility surface and update consumers and documentation when it changes.

### Regeneration and review checklist

1. Modify [src/learnloop/teacher/intake.py](../../../../../../src/learnloop/teacher/intake.py) and its owning tests.
2. Regenerate [[Module Catalog]] so imports, symbols, source provenance, and test anchors remain current.
3. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_validate.py`.
4. If ownership or workflow behavior changed, update the linked canonical concept or workflow note—not a duplicate explanation here.
