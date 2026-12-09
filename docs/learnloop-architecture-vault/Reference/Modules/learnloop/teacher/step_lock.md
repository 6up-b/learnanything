---
title: "learnloop.teacher.step_lock"
type: "module-reference"
status: "current"
refactor_status: "ACTIVE"
version: "1.0.0"
source_path: "src/learnloop/teacher/step_lock.py"
source_paths:
  - "src/learnloop/teacher/step_lock.py"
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
  - "learnloop.teacher.step_lock module"
  - "src/learnloop/teacher/step_lock.py"
tags:
  - "docs/module"
  - "architecture/reference"
  - "refactor/active"
  - "layer/domain"
  - "package/learnloop-teacher"
---

# `learnloop.teacher.step_lock`

> [!info] Generated source reference
> Facts in this note are generated from the Python AST and repository tests, at the commit in [[Reference/_generated|Generated Reference Provenance]]. Purpose and change guidance are conservative inferences from those facts. Regenerate with `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_generate.py`; do not hand-edit generated sections.

Up: [[Reference/Modules/learnloop/teacher/_package|learnloop.teacher]] · Root: [[Module Catalog]] · Jump to [[#Public API|API]], [[#Who imports or calls it|callers]], [[#Tests that define behavior|tests]], or [[#Modification guidance|change guidance]].

## Why this module exists

`learnloop.teacher.step_lock` exists within [[Reference/Modules/learnloop/teacher/_package|learnloop.teacher]] to own the behavior summarized by its module contract: Who may change a vault's lessons, and when: the lesson lock.

The authoritative system-level explanation remains in [[Architecture Overview]]; this note records where this source module participates rather than restating those concepts.

^module-purpose

## Source facts

| Fact | Value |
|---|---|
| Source | [src/learnloop/teacher/step_lock.py](../../../../../../src/learnloop/teacher/step_lock.py) |
| Source lines | 545 |
| Owning package | [[Reference/Modules/learnloop/teacher/_package|learnloop.teacher]] |
| Architecture layer | `domain` |
| Refactor status | `ACTIVE` |

## Public API

- `class StepLockError(RuntimeError)` ([source](../../../../../../src/learnloop/teacher/step_lock.py), line 77) — The lesson lock could not be taken.
- `class Holder` ([source](../../../../../../src/learnloop/teacher/step_lock.py), line 82) — Who holds the lock exclusively, as its file says (words only; ``lesson_id`` None when it says nothing).
  - `as_dict(self) -> dict[str, Any]` (line 92; public)
- `class LessonBusy(StepLockError)` ([source](../../../../../../src/learnloop/teacher/step_lock.py), line 97) — Another holder kept the lock past the wait: a step runs (``holder``), or shared holders kept a step out.
  - `__init__(self, message: str, *, holder: Holder | None) -> None` (line 100; internal)
- `class StepLockUnavailable(StepLockError)` ([source](../../../../../../src/learnloop/teacher/step_lock.py), line 105) — The lock file cannot be created or opened: every holder is refused (§7.6).
- `class StepWaitCancelled(StepLockError)` ([source](../../../../../../src/learnloop/teacher/step_lock.py), line 109) — A waiting acquire was told to stop (its context closed) before it got the lock.
- `class LockOrderViolation(RuntimeError)` ([source](../../../../../../src/learnloop/teacher/step_lock.py), line 113) — The lesson lock was asked for out of order (§7.3), or again on a thread that holds it, without its token.
- `lock_path(sqlite_path: Path | str) -> Path` ([source](../../../../../../src/learnloop/teacher/step_lock.py), line 117) — One lock per database file, however its path is spelled (a relative path, a symlink).
- `background_capable() -> bool` ([source](../../../../../../src/learnloop/teacher/step_lock.py), line 123) — Whether lesson steps may run in the background here (§7.6): only with cross-process ``flock``.
- `check_order(repository: Any | None) -> None` ([source](../../../../../../src/learnloop/teacher/step_lock.py), line 132) — Refuse to take the lesson lock inside a transaction of ``repository``, inside the vault mutation lock or inside the completion lock: those are taken after it, never before (§7.3).
- `class StepToken` ([source](../../../../../../src/learnloop/teacher/step_lock.py), line 159) — The lock, held: handed from the admitting request to its work and passed to internal calls.
  - `held(self) -> bool` (line 175; public)
  - `covers(self, path: Path, mode: str) -> bool` (line 178; public) — Whether this token already holds what ``mode`` on ``path`` needs (exclusive covers shared).
  - `release(self) -> None` (line 183; public) — Let the lock go, from whichever thread holds the token now (a handoff releases where the work ends).
- `held_here(sqlite_path: Path | str) -> bool` ([source](../../../../../../src/learnloop/teacher/step_lock.py), line 243) — This thread took the lesson lock of this database and the token it got is not released (by any thread).
- `acquire(repository: Any, *, mode: str, wait_s: float | None, kind: str, lesson_id: str | None=None, request_id: str | None=None, token: StepToken | None=None, cancelled: Callable[[], bool] | None=None) -> StepToken` ([source](../../../../../../src/learnloop/teacher/step_lock.py), line 252) — Take the lesson lock of ``repository``'s database in ``mode``.
- `hold(repository: Any, *, mode: str, wait_s: float | None, kind: str, lesson_id: str | None=None, request_id: str | None=None, token: StepToken | None=None, cancelled: Callable[[], bool] | None=None) -> Iterator[StepToken]` ([source](../../../../../../src/learnloop/teacher/step_lock.py), line 301) — :func:`acquire` for the block; a token passed in is left held (its owner releases it).
- `admission_lock_path(sqlite_path: Path | str) -> Path` ([source](../../../../../../src/learnloop/teacher/step_lock.py), line 318)
- `admission(repository: Any, *, wait_s: float | None=ADMISSION_WAIT_S) -> Iterator[bool]` ([source](../../../../../../src/learnloop/teacher/step_lock.py), line 323) — The admission lock, exclusive, for the block: yields True when held, False when ``wait_s`` passed without it (None: waits until it is free).
- `acquire_admitted(repository: Any, *, wait_s: float | None, kind: str, lesson_id: str | None=None, request_id: str | None=None) -> StepToken` ([source](../../../../../../src/learnloop/teacher/step_lock.py), line 384) — :func:`acquire` exclusively for a step's admission, inside :func:`admission`, one deadline (``wait_s``; None: none, for either) for the two: every boundary debt committed before this returns is visible to the step's drain, which runs before its first write.
- `running_step(sqlite_path: Path | str) -> Holder | None` ([source](../../../../../../src/learnloop/teacher/step_lock.py), line 459) — The step holding this database's lesson lock now, or None (no model call, nothing written, no waiting).

### Module constants

- `LOCK_NAME` ([src/learnloop/teacher/step_lock.py](../../../../../../src/learnloop/teacher/step_lock.py), line 61)
- `ADMISSION_LOCK_NAME` ([src/learnloop/teacher/step_lock.py](../../../../../../src/learnloop/teacher/step_lock.py), line 64)
- `EXCLUSIVE` ([src/learnloop/teacher/step_lock.py](../../../../../../src/learnloop/teacher/step_lock.py), line 65)
- `SHARED` ([src/learnloop/teacher/step_lock.py](../../../../../../src/learnloop/teacher/step_lock.py), line 66)
- `ADMISSION_WAIT_S` ([src/learnloop/teacher/step_lock.py](../../../../../../src/learnloop/teacher/step_lock.py), line 69)
- `_POLL_INTERVAL_S` ([src/learnloop/teacher/step_lock.py](../../../../../../src/learnloop/teacher/step_lock.py), line 71)
- `UNAVAILABLE_MESSAGE` ([src/learnloop/teacher/step_lock.py](../../../../../../src/learnloop/teacher/step_lock.py), line 74)
- `_LIVE` ([src/learnloop/teacher/step_lock.py](../../../../../../src/learnloop/teacher/step_lock.py), line 240)
- `_ADMISSION_GATES` ([src/learnloop/teacher/step_lock.py](../../../../../../src/learnloop/teacher/step_lock.py), line 373)
- `_MEMORY` ([src/learnloop/teacher/step_lock.py](../../../../../../src/learnloop/teacher/step_lock.py), line 530)
- `_MEMORY_GUARD` ([src/learnloop/teacher/step_lock.py](../../../../../../src/learnloop/teacher/step_lock.py), line 531)

### Explicit exports

`__all__` declares:

- `ADMISSION_LOCK_NAME`
- `ADMISSION_WAIT_S`
- `EXCLUSIVE`
- `LOCK_NAME`
- `SHARED`
- `UNAVAILABLE_MESSAGE`
- `Holder`
- `LessonBusy`
- `LockOrderViolation`
- `StepLockError`
- `StepLockUnavailable`
- `StepToken`
- `StepWaitCancelled`
- `acquire`
- `acquire_admitted`
- `admission`
- `admission_lock_path`
- `background_capable`
- `check_order`
- `held_here`
- `hold`
- `lock_path`
- `running_step`

## Internal implementation anchors

- `_in_transaction(repository: Any) -> bool` ([source](../../../../../../src/learnloop/teacher/step_lock.py), line 144) — This thread is inside ``repository.atomic()``, or the connection it pinned holds an open transaction (read through the repository's per-thread pin, which has no public reader beside ``in_atomic``).
- `class _LiveTokens` ([source](../../../../../../src/learnloop/teacher/step_lock.py), line 218) — Every token not yet released, in this process, whichever thread holds it now (review fix: a token handed to another thread and released there no longer counts as held by the thread that acquired it).
- `_admission_gate(path: Path) -> threading.Lock` ([source](../../../../../../src/learnloop/teacher/step_lock.py), line 376)
- `_flock(descriptor: int, path: Path, mode: str, *, deadline: float | None, cancelled: Callable[[], bool] | None) -> None` ([source](../../../../../../src/learnloop/teacher/step_lock.py), line 400)
- `_holder_record(mode: str, kind: str, lesson_id: str | None, request_id: str | None) -> dict[str, Any]` ([source](../../../../../../src/learnloop/teacher/step_lock.py), line 418)
- `_write_holder(descriptor: int, record: dict[str, Any]) -> None` ([source](../../../../../../src/learnloop/teacher/step_lock.py), line 423)
- `_clear_holder(descriptor: int) -> None` ([source](../../../../../../src/learnloop/teacher/step_lock.py), line 432)
- `_holder_of(text: str) -> Holder` ([source](../../../../../../src/learnloop/teacher/step_lock.py), line 439)
- `_read_holder_path(path: Path) -> Holder` ([source](../../../../../../src/learnloop/teacher/step_lock.py), line 452)
- `class _MemoryLock` ([source](../../../../../../src/learnloop/teacher/step_lock.py), line 488) — A readers-writer lock in this process only: what the lesson lock is without ``fcntl``.
- `_memory_lock(path: Path) -> _MemoryLock` ([source](../../../../../../src/learnloop/teacher/step_lock.py), line 534)

## Who imports or calls it

> [!note] Static evidence boundary
> “Calls” below means a direct call through a statically imported name that the AST can resolve. Registry, entry-point, reflection, and string-based dispatch can add runtime consumers.

- [[Reference/Modules/learnloop/followup_run/jobs|learnloop.followup_run.jobs]] — imports `module`
- [[Reference/Modules/learnloop/followup_run/lesson_delayed|learnloop.followup_run.lesson_delayed]] — imports `module`; statically calls `acquire`
- [[Reference/Modules/learnloop/followup_run/lesson_probe|learnloop.followup_run.lesson_probe]] — imports `module`; statically calls `hold`
- [[Reference/Modules/learnloop/teacher/boundary_debts|learnloop.teacher.boundary_debts]] — imports `module`; statically calls `acquire`, `admission`, `check_order`
- [[Reference/Modules/learnloop/teacher/intake|learnloop.teacher.intake]] — imports `module`; statically calls `hold`, `running_step`
- [[Reference/Modules/learnloop/teacher/inventory|learnloop.teacher.inventory]] — imports `ADMISSION_WAIT_S`
- [[Reference/Modules/learnloop/teacher/service|learnloop.teacher.service]] — imports `module`; statically calls `acquire`, `acquire_admitted`, `running_step`
- [[Reference/Modules/learnloop_sidecar/handlers/lesson|learnloop_sidecar.handlers.lesson]] — imports `module`

## Dependencies

### LearnLoop dependencies

- [[Reference/Modules/learnloop/attempts/completion_lock|learnloop.attempts.completion_lock]] — imports `module`; calls `held_by_this_thread`
- [[Reference/Modules/learnloop/clock|learnloop.clock]] — imports `utc_now_iso`; calls `utc_now_iso`
- [[Reference/Modules/learnloop/db/connection|learnloop.db.connection]] — imports `BUSY_TIMEOUT_MS`
- [[Reference/Modules/learnloop/vault_lock|learnloop.vault_lock]] — imports `module`; calls `held_by_this_thread`

### Platform and third-party dependencies

- Standard library: `__future__`, `collections`, `contextlib`, `dataclasses`, `errno`, `fcntl`, `json`, `os`, `pathlib`, `threading`, `time`, `typing`
- Third party: none imported directly

## Larger workflow participation

Use this module in context through:

- [[Initialize a Vault]]
- [[Start a Learning Cycle]]

Static participation evidence comes from [[Reference/Modules/learnloop/followup_run/jobs|learnloop.followup_run.jobs]], [[Reference/Modules/learnloop/followup_run/lesson_delayed|learnloop.followup_run.lesson_delayed]], [[Reference/Modules/learnloop/followup_run/lesson_probe|learnloop.followup_run.lesson_probe]], [[Reference/Modules/learnloop/teacher/boundary_debts|learnloop.teacher.boundary_debts]], [[Reference/Modules/learnloop/teacher/intake|learnloop.teacher.intake]] and 3 more.

The workflow notes own end-to-end sequencing; this reference owns only the module-level source map, contracts, and change surface.

## Tests that define behavior

- [tests/lesson_steps_ls6a_helpers.py](../../../../../../tests/lesson_steps_ls6a_helpers.py) — direct import
- [tests/test_lesson_steps_ls2.py](../../../../../../tests/test_lesson_steps_ls2.py) — direct import
  - `test_ls2_2_sigkill_of_the_holder_frees_the_lock_at_once`
  - `test_ls2_5_a_forked_child_releasing_a_token_leaves_the_parents_lock_held`
  - `test_ls2_5_a_lesson_step_inside_a_transaction_is_refused_before_it_writes`
  - `test_ls2_5_a_stop_is_honoured_before_any_attempt_even_with_the_lock_free`
  - `test_ls2_5_a_token_handed_to_another_thread_and_released_there_frees_the_acquiring_thread`
  - `test_ls2_5_the_acquire_refuses_inside_a_transaction_the_vault_lock_or_the_completion_lock`
  - `test_ls2_6_without_fcntl_background_is_off_and_the_lock_is_in_process_only`
  - `test_ls2_7_a_probe_stranded_while_the_lock_was_unavailable_is_refused_once_the_lock_is_back`
  - `test_ls2_7_an_unopenable_lock_file_refuses_writers_and_held_requests`
- [tests/test_lesson_steps_ls2_census.py](../../../../../../tests/test_lesson_steps_ls2_census.py) — direct import
  - `test_ls2_8_every_capture_of_a_lesson_paid_answer_happens_while_the_lesson_lock_is_held`
  - `test_ls2_8_every_lesson_write_happens_while_the_lesson_lock_is_held`
  - `test_ls2_8_every_outbox_write_happens_while_the_lesson_lock_is_held`
- [tests/test_lesson_steps_ls3.py](../../../../../../tests/test_lesson_steps_ls3.py) — direct import
  - `test_ls3_7_a_discard_waits_out_no_step_it_cannot_overlap`
- [tests/test_lesson_steps_ls4.py](../../../../../../tests/test_lesson_steps_ls4.py) — direct import
  - `test_ls4_6_the_note_is_read_only_and_absent_while_a_step_holds_the_lock`
- [tests/test_lesson_steps_ls5.py](../../../../../../tests/test_lesson_steps_ls5.py) — direct import
  - `test_ls5_5_an_item_write_does_not_depend_on_the_lesson_lock`
  - `test_ls5_7_an_item_file_that_keeps_changing_refuses_the_admission_with_nothing_written`
  - `test_ls5_8_a_pending_inputs_retry_refused_unsettled_stays_pending_and_its_discard_releases_it`
- [tests/test_lesson_steps_ls6a_census.py](../../../../../../tests/test_lesson_steps_ls6a_census.py) — direct import
  - `test_a_step_is_admitted_at_once_while_an_answer_is_being_graded`
  - `test_answers_complete_beside_a_step_held_in_another_process_without_the_lesson_lock`
- [tests/test_lesson_steps_ls6a_debts.py](../../../../../../tests/test_lesson_steps_ls6a_debts.py) — direct import
  - `test_an_admission_waits_for_a_boundary_caught_between_its_failed_attempt_and_its_debt`
  - `test_every_partial_receipt_is_written_while_the_lesson_lock_is_held`
- [tests/test_lesson_steps_ls6a_edges.py](../../../../../../tests/test_lesson_steps_ls6a_edges.py) — direct import
  - `test_a_boundary_whose_lock_cannot_be_opened_keeps_a_debt_and_writes_no_receipt`
  - `test_a_positive_budget_is_shared_by_the_admission_and_the_lesson_lock`
  - `test_a_view_falls_back_to_the_read_only_view_at_once_while_the_admission_is_held`
  - `test_the_screen_job_waits_when_the_lock_cannot_be_opened`

## Modification guidance

- Make changes here when the responsibility remains step lock within learnloop.teacher; otherwise move the behavior to its owning boundary.
- Run the directly importing tests below, then the architecture/import-linter checks when imports or public ownership change.
- Treat `__all__` as an intentional compatibility surface and update consumers and documentation when it changes.

### Regeneration and review checklist

1. Modify [src/learnloop/teacher/step_lock.py](../../../../../../src/learnloop/teacher/step_lock.py) and its owning tests.
2. Regenerate [[Module Catalog]] so imports, symbols, source provenance, and test anchors remain current.
3. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_validate.py`.
4. If ownership or workflow behavior changed, update the linked canonical concept or workflow note—not a duplicate explanation here.
