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
| Source lines | 287 |
| Owning package | [[Reference/Modules/learnloop/teacher/_package|learnloop.teacher]] |
| Architecture layer | `domain` |
| Refactor status | `ACTIVE` |

## Public API

- `class InputReused(ValueError)` ([source](../../../../../../src/learnloop/teacher/intake.py), line 75) — The request id was already used for another input (§5.5).
- `class IntakeLost(RuntimeError)` ([source](../../../../../../src/learnloop/teacher/intake.py), line 79) — The input's row was no longer pending when its terminal state was written: the transaction rolls back.
- `split(action: str, payload: Mapping[str, Any]) -> tuple[dict[str, Any], dict[str, Any]]` ([source](../../../../../../src/learnloop/teacher/intake.py), line 83) — (the action's reference, its words) from what the client sent.
- `input_hash(*, lesson_id: str | None, action: str, ref: Mapping[str, Any], based_on_seq: int | None, payload: Mapping[str, Any]) -> str` ([source](../../../../../../src/learnloop/teacher/intake.py), line 91) — The input's identity (§5.1): lesson, action, reference, revision and words.
- `find(repository: Any, request_id: str) -> dict[str, Any] | None` ([source](../../../../../../src/learnloop/teacher/intake.py), line 101)
- `answer(row: Mapping[str, Any]) -> dict[str, Any]` ([source](../../../../../../src/learnloop/teacher/intake.py), line 108) — What the screen is told of an input: its id, its state and what it names.
- `refusal(row: Mapping[str, Any]) -> tuple[str, str]` ([source](../../../../../../src/learnloop/teacher/intake.py), line 115) — (error code, words) a ``returned`` input is answered with.
- `class Intake` ([source](../../../../../../src/learnloop/teacher/intake.py), line 124) — The handle a lesson step's sites write the input's terminal state through (§5.3).
  - `acknowledge(self, connection: Any, state: str, row_id: str | None, *, disposition: str | None=None) -> None` (line 135; public) — Inside the caller's transaction: the input's terminal state, naming ``row_id``.
  - `journaled(self, connection: Any, row_id: str) -> None` (line 147; public)
  - `settle(self, connection: Any, row_id: str | None) -> None` (line 150; public)
  - `done(self, connection: Any, row_id: str | None) -> None` (line 153; public)
  - `refuse(self, repository: Any, disposition: str) -> None` (line 156; public) — ``returned`` with ``disposition``, in its own transaction; the words stay (§5.4).
- `replace(connection: Any, request_id: str, *, clock: Clock | None) -> None` ([source](../../../../../../src/learnloop/teacher/intake.py), line 163) — A journaled replacement's predecessor: a returned one's words are released; one still pending (the learner sent edited words under a new id) is returned ``replaced`` and released, since its words were sent again.
- `resolve_other(connection: Any, request_id: str | None, state: str, row_id: str | None, *, disposition: str | None=None, clock: Clock | None=None) -> bool` ([source](../../../../../../src/learnloop/teacher/intake.py), line 176) — Inside the caller's transaction: another pending input's terminal state (the close's rule, §5.3).
- `admit(repository: Any, *, request_id: str, lesson_id: str, hash_lesson_id: str | None, action: str, ref: Mapping[str, Any], based_on_seq: int | None, replaces: str | None, payload: Mapping[str, Any], clock: Clock | None, run: str=RUN_ID) -> Intake | dict[str, Any]` ([source](../../../../../../src/learnloop/teacher/intake.py), line 187) — Under the lesson lock: the input's row, written before any work (§5.2).
- `reused_or_terminal(repository: Any, *, request_id: str, hash_lesson_id: str | None, action: str, ref: Mapping[str, Any], based_on_seq: int | None, payload: Mapping[str, Any]) -> dict[str, Any] | None` ([source](../../../../../../src/learnloop/teacher/intake.py), line 212) — Before the lock: a terminal row of the same input (answered from at once, whatever step runs), or None.
- `pending_inputs(repository: Any, *, lesson_id: str | None=None, request_ids: Sequence[str]=()) -> dict[str, Any]` ([source](../../../../../../src/learnloop/teacher/intake.py), line 227) — ``lesson.pending_inputs`` (§5.5), model-free and read-only: every input whose words are still the learner's to act on (``pending``, or ``returned`` with its words), one lesson's or the vault's, each with whether its lesson exists (an opening that died before its lesson row) and…
- `release(repository: Any, request_id: str, *, clock: Clock | None=None) -> dict[str, Any]` ([source](../../../../../../src/learnloop/teacher/intake.py), line 260) — ``lesson.input_release`` (§5.4): the learner discards an input's words.

### Module constants

- `RUN_ID` ([src/learnloop/teacher/intake.py](../../../../../../src/learnloop/teacher/intake.py), line 41)
- `REFERENCE_KEYS` ([src/learnloop/teacher/intake.py](../../../../../../src/learnloop/teacher/intake.py), line 44)
- `WORD_KEYS` ([src/learnloop/teacher/intake.py](../../../../../../src/learnloop/teacher/intake.py), line 50)
- `RETURNED_WORDS` ([src/learnloop/teacher/intake.py](../../../../../../src/learnloop/teacher/intake.py), line 59)
- `DISPOSITION_CODES` ([src/learnloop/teacher/intake.py](../../../../../../src/learnloop/teacher/intake.py), line 72)

### Explicit exports

`__all__` declares:

- `DONE`
- `JOURNALED`
- `PENDING`
- `RETURNED`
- `RUN_ID`
- `SETTLED`
- `InputReused`
- `Intake`
- `IntakeLost`
- `admit`
- `answer`
- `find`
- `input_hash`
- `pending_inputs`
- `refusal`
- `release`
- `replace`
- `resolve_other`
- `reused_or_terminal`
- `split`

## Internal implementation anchors

- `_unknown(request_id: str) -> dict[str, Any]` ([source](../../../../../../src/learnloop/teacher/intake.py), line 254) — A request id the outbox never received (``state`` None): nothing of it reached the lesson.

## Who imports or calls it

> [!note] Static evidence boundary
> “Calls” below means a direct call through a statically imported name that the AST can resolve. Registry, entry-point, reflection, and string-based dispatch can add runtime consumers.

- [[Reference/Modules/learnloop/teacher/service|learnloop.teacher.service]] — imports `module`; statically calls `admit`, `answer`, `find`, `refusal`, `resolve_other`, `reused_or_terminal`, `split`
- [[Reference/Modules/learnloop_sidecar/handlers/lesson|learnloop_sidecar.handlers.lesson]] — imports `module`; statically calls `pending_inputs`, `release`

## Dependencies

### LearnLoop dependencies

- [[Reference/Modules/learnloop/clock|learnloop.clock]] — imports `Clock`, `utc_now_iso`; calls `utc_now_iso`
- [[Reference/Modules/learnloop/db/stores/lesson_inputs|learnloop.db.stores.lesson_inputs]] — imports `module`; calls `get`, `insert`, `many`, `readmit`, `release_payload`, `resolve`, `tables_present`, `unresolved`
- [[Reference/Modules/learnloop/db/stores/lessons|learnloop.db.stores.lessons]] — imports `module`; calls `lesson`
- [[Reference/Modules/learnloop/ids|learnloop.ids]] — imports `new_ulid`; calls `new_ulid`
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

## Modification guidance

- Make changes here when the responsibility remains intake within learnloop.teacher; otherwise move the behavior to its owning boundary.
- Run the directly importing tests below, then the architecture/import-linter checks when imports or public ownership change.
- Treat `__all__` as an intentional compatibility surface and update consumers and documentation when it changes.

### Regeneration and review checklist

1. Modify [src/learnloop/teacher/intake.py](../../../../../../src/learnloop/teacher/intake.py) and its owning tests.
2. Regenerate [[Module Catalog]] so imports, symbols, source provenance, and test anchors remain current.
3. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_validate.py`.
4. If ownership or workflow behavior changed, update the linked canonical concept or workflow note—not a duplicate explanation here.
