---
title: "learnloop.db.stores.model_calls"
type: "module-reference"
status: "current"
refactor_status: "ACTIVE"
version: "1.0.0"
source_path: "src/learnloop/db/stores/model_calls.py"
source_paths:
  - "src/learnloop/db/stores/model_calls.py"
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
  - "learnloop.db.stores.model_calls module"
  - "src/learnloop/db/stores/model_calls.py"
tags:
  - "docs/module"
  - "architecture/reference"
  - "refactor/active"
  - "layer/infrastructure"
  - "package/learnloop-db-stores"
---

# `learnloop.db.stores.model_calls`

> [!info] Generated source reference
> Facts in this note are generated from the Python AST and repository tests, at the commit in [[Reference/_generated|Generated Reference Provenance]]. Purpose and change guidance are conservative inferences from those facts. Regenerate with `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_generate.py`; do not hand-edit generated sections.

Up: [[Reference/Modules/learnloop/db/stores/_package|learnloop.db.stores]] · Root: [[Module Catalog]] · Jump to [[#Public API|API]], [[#Who imports or calls it|callers]], [[#Tests that define behavior|tests]], or [[#Modification guidance|change guidance]].

## Why this module exists

`learnloop.db.stores.model_calls` exists within [[Reference/Modules/learnloop/db/stores/_package|learnloop.db.stores]] to own the behavior summarized by its module contract: Short transactions for call receipts and validated ingestion checkpoints.

The authoritative system-level explanation remains in [[State and Persistence]], [[Architecture Overview]]; this note records where this source module participates rather than restating those concepts.

^module-purpose

## Source facts

| Fact | Value |
|---|---|
| Source | [src/learnloop/db/stores/model_calls.py](../../../../../../../src/learnloop/db/stores/model_calls.py) |
| Source lines | 410 |
| Owning package | [[Reference/Modules/learnloop/db/stores/_package|learnloop.db.stores]] |
| Architecture layer | `infrastructure` |
| Refactor status | `ACTIVE` |

## Public API

- `root_calls(connection: Any, *, owner_kind: str, owner_id: str, question_set_version: str) -> int` ([source](../../../../../../../src/learnloop/db/stores/model_calls.py), line 25) — Logical model calls (root receipts) one owner made under one question set, failed and unfinished ones included: a receipt is written before its request is sent, so each is a call that may have been paid for.
- `annotate_started_receipt(connection: Any, call_id: str, notes: dict[str, Any]) -> None` ([source](../../../../../../../src/learnloop/db/stores/model_calls.py), line 37) — Attach request metadata before send, in the decision writer's transaction.
- `finish_receipt(connection: Any, event: dict[str, Any], *, owner_kind: str, owner_id: str) -> bool` ([source](../../../../../../../src/learnloop/db/stores/model_calls.py), line 48) — Finalize a started receipt on the caller's connection (the caller owns the transaction); whether it was this owner's started receipt.
- `capture_window(request_seconds: float | None) -> float` ([source](../../../../../../../src/learnloop/db/stores/model_calls.py), line 69) — Lesson steps spec §16 ``capture_window``: how long a capture's transaction is retried while the database is busy, holding the paid answer in memory.
- `class PaidCapture` ([source](../../../../../../../src/learnloop/db/stores/model_calls.py), line 84) — A paid answer's restorable envelope (lesson steps spec §8.1): one ``model_work_checkpoints`` row, written in the transaction that finishes the operation's receipt, with an explicit writer-fence check in that transaction, so a stale writer's capture and receipt roll back together…
  - `__init__(self, sqlite_path: Path | str, *, envelope: Callable[[Any], tuple[str, str, dict[str, Any]]], window_s: float) -> None` (line 94; internal)
  - `key(self) -> str | None` (line 103; public)
  - `bind(self, answer: Any) -> None` (line 106; public)
  - `mapped(self, convert: Callable[[Any], Any]) -> 'PaidCapture'` (line 109; public) — This capture for an answer that arrives in another shape (``convert`` turns it into the one the envelope reads): binding or committing the returned view binds and commits this one.
  - `covers(self, sqlite_path: Path | str) -> bool` (line 115; public)
  - `commit_alone(self) -> None` (line 118; public)
  - `commit(self, receipt: Callable[[Any, str], None] | None) -> None` (line 121; public) — Write the envelope (and, with ``receipt``, finish its receipt, naming the envelope's key on it) in one fenced transaction, retried while busy within the window.
  - `_transaction(self, receipt: Callable[[Any, str], None] | None) -> None` (line 142; internal)
- `insert_checkpoint(connection: Any, cache_key: str, *, purpose: str, result: dict[str, Any], usage: dict[str, Any] | None=None) -> None` ([source](../../../../../../../src/learnloop/db/stores/model_calls.py), line 199) — Write a checkpoint once on the caller's connection (the caller owns the transaction).
- `update_checkpoint(connection: Any, cache_key: str, *, expected: Any, result: Any) -> bool` ([source](../../../../../../../src/learnloop/db/stores/model_calls.py), line 208) — Replace one checkpoint's answer while it is still ``expected`` (the stored text, compared as :func:`delete_checkpoint` compares it), on the caller's connection: a change another process made first is never overwritten.
- `checkpoints_under(connection: Any, prefix: str) -> list[dict[str, Any]]` ([source](../../../../../../../src/learnloop/db/stores/model_calls.py), line 220) — Every checkpoint whose key starts with ``prefix``, oldest first.
- `delete_checkpoint(connection: Any, cache_key: str, *, result: Any=None) -> None` ([source](../../../../../../../src/learnloop/db/stores/model_calls.py), line 230) — Delete one checkpoint on the caller's connection (the caller owns the transaction).
- `class ModelCallStoreMixin` ([source](../../../../../../../src/learnloop/db/stores/model_calls.py), line 244)
  - `record_model_event(self, action: str, event: dict[str, Any], *, owner_kind: str, owner_id: str) -> None` (line 245; public)
  - `model_call_roots_since(self, *, owner_kind: str, since: str) -> int` (line 287; public) — Logical model calls (root receipts) of one owner kind started at or after ``since`` -- failed and unfinished calls included, since a receipt is written before its request is sent.
  - `model_call_roots_for(self, *, owner_kind: str, owner_id: str, question_set_version: str) -> int` (line 300; public) — :func:`root_calls` in a connection of its own.
  - `model_call_times(self, *, owner_kind: str, owner_id: str) -> list[dict[str, Any]]` (line 307; public) — When each of one owner's model calls was sent and, once it finished, ended: ``id``, ``status``, ``started_at``, ``finished_at``, oldest first.
  - `model_call_spend_rows(self, *, started_since: str | None=None, owner_kind: str | None=None, owner_ids: Any=None) -> list[dict[str, Any]]` (line 320; public) — Usage rows for spend accounting: every receipt (usage lands on the innermost one), optionally since an ISO time and for some owners.
  - `model_route_receipts(self) -> list[dict[str, Any]]` (line 351; public) — Root receipts, oldest first, for the doctor's route health.
  - `model_checkpoint(self, cache_key: str) -> dict[str, Any] | None` (line 369; public)
  - `save_model_checkpoint(self, cache_key: str, *, purpose: str, result: dict[str, Any], usage: dict[str, Any] | None=None) -> None` (line 374; public)
  - `replace_model_checkpoint(self, cache_key: str, *, purpose: str, result: dict[str, Any], usage: dict[str, Any] | None=None) -> None` (line 381; public) — Replace whatever checkpoint ``cache_key`` holds with ``result`` in one transaction (a short connection of its own, as a save is): a failure between the removal and the save leaves the old checkpoint, never none.
  - `model_checkpoints_under(self, prefix: str) -> list[dict[str, Any]]` (line 390; public)
  - `update_model_checkpoint(self, cache_key: str, *, expected: Any, result: Any) -> bool` (line 394; public)
  - `discard_model_checkpoint(self, cache_key: str, *, result: Any=None) -> None` (line 399; public) — Delete a checkpoint whose stored result no longer validates, or whose answer the quality gates rejected.

### Module constants

- `LABEL_FIELDS` ([src/learnloop/db/stores/model_calls.py](../../../../../../../src/learnloop/db/stores/model_calls.py), line 19)
- `_FINISH_FIELDS` ([src/learnloop/db/stores/model_calls.py](../../../../../../../src/learnloop/db/stores/model_calls.py), line 22)

## Internal implementation anchors

- `_busy(error: sqlite3.OperationalError) -> bool` ([source](../../../../../../../src/learnloop/db/stores/model_calls.py), line 79)
- `class _MappedCapture` ([source](../../../../../../../src/learnloop/db/stores/model_calls.py), line 161)
- `class _ReceiptFinish` ([source](../../../../../../../src/learnloop/db/stores/model_calls.py), line 186) — The receipt half of a capture's transaction: :func:`finish_receipt` for one event and owner.

## Who imports or calls it

> [!note] Static evidence boundary
> “Calls” below means a direct call through a statically imported name that the AST can resolve. Registry, entry-point, reflection, and string-based dispatch can add runtime consumers.

- [[Reference/Modules/learnloop/adaptive_difficulty/claims|learnloop.adaptive_difficulty.claims]] — imports `delete_checkpoint`, `insert_checkpoint`; statically calls `delete_checkpoint`, `insert_checkpoint`
- [[Reference/Modules/learnloop/attempts/paid_results|learnloop.attempts.paid_results]] — imports `checkpoints_under`, `update_checkpoint`; statically calls `checkpoints_under`, `update_checkpoint`
- [[Reference/Modules/learnloop/attempts/reveal_verdict_job|learnloop.attempts.reveal_verdict_job]] — imports `root_calls`; statically calls `root_calls`
- [[Reference/Modules/learnloop/db/repositories|learnloop.db.repositories]] — imports `ModelCallStoreMixin`
- [[Reference/Modules/learnloop/followup_run/contract_job|learnloop.followup_run.contract_job]] — imports `insert_checkpoint`; statically calls `insert_checkpoint`
- [[Reference/Modules/learnloop/hints/map_builder|learnloop.hints.map_builder]] — imports `delete_checkpoint`, `finish_receipt`, `insert_checkpoint`; statically calls `delete_checkpoint`, `finish_receipt`, `insert_checkpoint`
- [[Reference/Modules/learnloop/teacher/checks|learnloop.teacher.checks]] — imports `PaidCapture`, `capture_window`; statically calls `PaidCapture`, `capture_window`
- [[Reference/Modules/learnloop/teacher/compaction|learnloop.teacher.compaction]] — imports `annotate_started_receipt`; statically calls `annotate_started_receipt`
- [[Reference/Modules/learnloop/teacher/intake|learnloop.teacher.intake]] — imports `delete_checkpoint`; statically calls `delete_checkpoint`
- [[Reference/Modules/learnloop/teacher/paid_work|learnloop.teacher.paid_work]] — imports `module`; statically calls `PaidCapture`
- [[Reference/Modules/learnloop/teacher/service|learnloop.teacher.service]] — imports `capture_window`, `delete_checkpoint`; statically calls `capture_window`, `delete_checkpoint`

## Dependencies

### LearnLoop dependencies

- [[Reference/Modules/learnloop/db/connection|learnloop.db.connection]] — imports `BUSY_TIMEOUT_MS`, `connect`; calls `connect`
- [[Reference/Modules/learnloop/db/paid_capture|learnloop.db.paid_capture]] — imports `ResultNotSaved`, `capture_in_finish`; calls `ResultNotSaved`, `capture_in_finish`
- [[Reference/Modules/learnloop/db/scopes|learnloop.db.scopes]] — imports `allow_late_model_records`; calls `allow_late_model_records`
- [[Reference/Modules/learnloop/db/stores/source_service|learnloop.db.stores.source_service]] — imports `ReservationReleased`, `released_reservations`; calls `ReservationReleased`, `released_reservations`
- [[Reference/Modules/learnloop/db/writer_fence|learnloop.db.writer_fence]] — imports `module`; calls `require_current`

### Platform and third-party dependencies

- Standard library: `__future__`, `contextlib`, `datetime`, `json`, `pathlib`, `sqlite3`, `time`, `typing`
- Third party: none imported directly

## Larger workflow participation

Use this module in context through:

- [[Inspect Persistent State]]
- [[Doctor Migrations and Recovery]]

Static participation evidence comes from [[Reference/Modules/learnloop/adaptive_difficulty/claims|learnloop.adaptive_difficulty.claims]], [[Reference/Modules/learnloop/attempts/paid_results|learnloop.attempts.paid_results]], [[Reference/Modules/learnloop/attempts/reveal_verdict_job|learnloop.attempts.reveal_verdict_job]], [[Reference/Modules/learnloop/db/repositories|learnloop.db.repositories]], [[Reference/Modules/learnloop/followup_run/contract_job|learnloop.followup_run.contract_job]] and 6 more.

The workflow notes own end-to-end sequencing; this reference owns only the module-level source map, contracts, and change surface.

## Tests that define behavior

- [tests/ad23_contract_helpers.py](../../../../../../../tests/ad23_contract_helpers.py) — direct import
- [tests/lesson_steps_ls4_helpers.py](../../../../../../../tests/lesson_steps_ls4_helpers.py) — direct import
- [tests/test_lesson_steps_ls1.py](../../../../../../../tests/test_lesson_steps_ls1.py) — direct import
  - `test_ls1_2_a_failure_while_replacing_a_saved_answer_keeps_the_old_one`
- [tests/test_lesson_steps_ls2_census.py](../../../../../../../tests/test_lesson_steps_ls2_census.py) — direct import
  - `test_ls2_8_every_capture_of_a_lesson_paid_answer_happens_while_the_lesson_lock_is_held`
- [tests/test_lesson_steps_ls4.py](../../../../../../../tests/test_lesson_steps_ls4.py) — direct import
- [tests/test_practice_index_dossiers.py](../../../../../../../tests/test_practice_index_dossiers.py) — direct import
  - `test_a_paid_answer_whose_checkpoint_failed_is_recovered_from_its_receipt`
  - `test_a_receipt_for_another_request_or_an_invalid_answer_is_not_recovered`
- [tests/test_practice_index_evaluation.py](../../../../../../../tests/test_practice_index_evaluation.py) — direct import
  - `test_paid_labels_and_queries_whose_checkpoint_failed_are_recovered_from_receipts`
- [tests/test_practice_index_find.py](../../../../../../../tests/test_practice_index_find.py) — direct import
  - `test_a_rerank_whose_checkpoint_failed_is_recovered_from_its_receipt`

## Modification guidance

- Change persistence mechanics or the owning table-family API here. Schema changes must include a migration, an explicit table role, and rebuild/compatibility review.
- Run the directly importing tests below, then the architecture/import-linter checks when imports or public ownership change.

### Regeneration and review checklist

1. Modify [src/learnloop/db/stores/model_calls.py](../../../../../../../src/learnloop/db/stores/model_calls.py) and its owning tests.
2. Regenerate [[Module Catalog]] so imports, symbols, source provenance, and test anchors remain current.
3. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_validate.py`.
4. If ownership or workflow behavior changed, update the linked canonical concept or workflow note—not a duplicate explanation here.
