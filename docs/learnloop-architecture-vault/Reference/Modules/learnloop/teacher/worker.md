---
title: "learnloop.teacher.worker"
type: "module-reference"
status: "current"
refactor_status: "ACTIVE"
version: "1.0.0"
source_path: "src/learnloop/teacher/worker.py"
source_paths:
  - "src/learnloop/teacher/worker.py"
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
  - "learnloop.teacher.worker module"
  - "src/learnloop/teacher/worker.py"
tags:
  - "docs/module"
  - "architecture/reference"
  - "refactor/active"
  - "layer/domain"
  - "package/learnloop-teacher"
---

# `learnloop.teacher.worker`

> [!info] Generated source reference
> Facts in this note are generated from the Python AST and repository tests, at the commit in [[Reference/_generated|Generated Reference Provenance]]. Purpose and change guidance are conservative inferences from those facts. Regenerate with `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_generate.py`; do not hand-edit generated sections.

Up: [[Reference/Modules/learnloop/teacher/_package|learnloop.teacher]] · Root: [[Module Catalog]] · Jump to [[#Public API|API]], [[#Who imports or calls it|callers]], [[#Tests that define behavior|tests]], or [[#Modification guidance|change guidance]].

## Why this module exists

`learnloop.teacher.worker` exists within [[Reference/Modules/learnloop/teacher/_package|learnloop.teacher]] to own the behavior summarized by its module contract: One worker per lesson: at most one model-capable execution of a lesson at a time.

The authoritative system-level explanation remains in [[Architecture Overview]]; this note records where this source module participates rather than restating those concepts.

^module-purpose

## Source facts

| Fact | Value |
|---|---|
| Source | [src/learnloop/teacher/worker.py](../../../../../../src/learnloop/teacher/worker.py) |
| Source lines | 176 |
| Owning package | [[Reference/Modules/learnloop/teacher/_package|learnloop.teacher]] |
| Architecture layer | `domain` |
| Refactor status | `ACTIVE` |

## Public API

- `class LessonBusy(Exception)` ([source](../../../../../../src/learnloop/teacher/worker.py), line 46) — Another worker owns the lesson.
  - `__init__(self, lesson_id: str) -> None` (line 49; internal)
- `class Claim` ([source](../../../../../../src/learnloop/teacher/worker.py), line 86) — A held claim: released once, by whoever finishes the work it was taken for.
  - `release(self) -> None` (line 94; public)
- `held(lesson_id: str) -> bool` ([source](../../../../../../src/learnloop/teacher/worker.py), line 106) — Whether the current context holds the lesson's claim.
- `owner(repository: Any, lesson_id: str) -> dict[str, Any] | None` ([source](../../../../../../src/learnloop/teacher/worker.py), line 112) — The live claim on the lesson, or None (none, or a stale one).
- `reserve(repository: Any, lesson_id: str) -> Claim` ([source](../../../../../../src/learnloop/teacher/worker.py), line 120) — Take the lesson's claim, or raise :class:`LessonBusy`.
- `working_on(claim: Claim) -> Iterator[None]` ([source](../../../../../../src/learnloop/teacher/worker.py), line 144) — Run under a claim taken elsewhere (a step job's thread): the work inside reuses it.
- `lesson_worker(repository: Any, lesson_id: str) -> Iterator[None]` ([source](../../../../../../src/learnloop/teacher/worker.py), line 155) — Be the lesson's one worker for the block: reuse the claim this context holds, else take it (refused with :class:`LessonBusy` while another worker owns the lesson) and release it after.
- `try_lesson_worker(repository: Any, lesson_id: str) -> Claim | None` ([source](../../../../../../src/learnloop/teacher/worker.py), line 170) — The claim when it is free (``lesson.view``'s recovery), else None: the caller then only reads.

### Module constants

- `WORKER_PURPOSE` ([src/learnloop/teacher/worker.py](../../../../../../src/learnloop/teacher/worker.py), line 32)
- `LESSON_BUSY_MESSAGE` ([src/learnloop/teacher/worker.py](../../../../../../src/learnloop/teacher/worker.py), line 34)
- `_START` ([src/learnloop/teacher/worker.py](../../../../../../src/learnloop/teacher/worker.py), line 37)
- `_HELD` ([src/learnloop/teacher/worker.py](../../../../../../src/learnloop/teacher/worker.py), line 39)
- `_LIVE` ([src/learnloop/teacher/worker.py](../../../../../../src/learnloop/teacher/worker.py), line 41)
- `_LIVE_LOCK` ([src/learnloop/teacher/worker.py](../../../../../../src/learnloop/teacher/worker.py), line 42)
- `LOG` ([src/learnloop/teacher/worker.py](../../../../../../src/learnloop/teacher/worker.py), line 43)

## Internal implementation anchors

- `_key(lesson_id: str) -> str` ([source](../../../../../../src/learnloop/teacher/worker.py), line 54)
- `_alive(pid: int) -> bool` ([source](../../../../../../src/learnloop/teacher/worker.py), line 58)
- `_stale(record: Any) -> bool` ([source](../../../../../../src/learnloop/teacher/worker.py), line 70) — A claim no running worker holds: its process is gone, or it is this process id's from an earlier start.

## Who imports or calls it

> [!note] Static evidence boundary
> “Calls” below means a direct call through a statically imported name that the AST can resolve. Registry, entry-point, reflection, and string-based dispatch can add runtime consumers.

- [[Reference/Modules/learnloop/teacher/service|learnloop.teacher.service]] — imports `module`; statically calls `held`, `lesson_worker`, `owner`, `try_lesson_worker`, `working_on`
- [[Reference/Modules/learnloop_sidecar/handlers/lesson|learnloop_sidecar.handlers.lesson]] — imports `module`; statically calls `reserve`, `working_on`

## Dependencies

### LearnLoop dependencies

- [[Reference/Modules/learnloop/clock|learnloop.clock]] — imports `utc_now_iso`; calls `utc_now_iso`
- [[Reference/Modules/learnloop/ids|learnloop.ids]] — imports `new_ulid`; calls `new_ulid`

### Platform and third-party dependencies

- Standard library: `__future__`, `collections`, `contextlib`, `contextvars`, `dataclasses`, `logging`, `os`, `threading`, `typing`
- Third party: none imported directly

## Larger workflow participation

Use this module in context through:

- [[Initialize a Vault]]
- [[Start a Learning Cycle]]

Static participation evidence comes from [[Reference/Modules/learnloop/teacher/service|learnloop.teacher.service]], [[Reference/Modules/learnloop_sidecar/handlers/lesson|learnloop_sidecar.handlers.lesson]].

The workflow notes own end-to-end sequencing; this reference owns only the module-level source map, contracts, and change surface.

## Tests that define behavior

No test imports this module directly. These tests exercise a direct production consumer:

- [tests/display_accounting_helpers.py](../../../../../../tests/display_accounting_helpers.py) — imports consumer [[Reference/Modules/learnloop/teacher/service|learnloop.teacher.service]]
- [tests/figures_prefetch_review_fixes_helpers.py](../../../../../../tests/figures_prefetch_review_fixes_helpers.py) — imports consumer [[Reference/Modules/learnloop/teacher/service|learnloop.teacher.service]]
- [tests/identity_pins_helpers.py](../../../../../../tests/identity_pins_helpers.py) — imports consumer [[Reference/Modules/learnloop/teacher/service|learnloop.teacher.service]]
- [tests/live_dialogue_contract_helpers.py](../../../../../../tests/live_dialogue_contract_helpers.py) — imports consumer [[Reference/Modules/learnloop/teacher/service|learnloop.teacher.service]]
- [tests/reader_rw5d_p4b_teacher_visuals_helpers.py](../../../../../../tests/reader_rw5d_p4b_teacher_visuals_helpers.py) — imports consumer [[Reference/Modules/learnloop/teacher/service|learnloop.teacher.service]]
- [tests/teacher_fakes.py](../../../../../../tests/teacher_fakes.py) — imports consumer [[Reference/Modules/learnloop/teacher/service|learnloop.teacher.service]]
- [tests/teacher_te1_lesson_helpers.py](../../../../../../tests/teacher_te1_lesson_helpers.py) — imports consumer [[Reference/Modules/learnloop/teacher/service|learnloop.teacher.service]]
- [tests/teacher_te1_review_fixes_helpers.py](../../../../../../tests/teacher_te1_review_fixes_helpers.py) — imports consumer [[Reference/Modules/learnloop/teacher/service|learnloop.teacher.service]]
- [tests/teacher_te2_probes_helpers.py](../../../../../../tests/teacher_te2_probes_helpers.py) — imports consumer [[Reference/Modules/learnloop/teacher/service|learnloop.teacher.service]]
- [tests/teacher_te2log_receipt_helpers.py](../../../../../../tests/teacher_te2log_receipt_helpers.py) — imports consumer [[Reference/Modules/learnloop/teacher/service|learnloop.teacher.service]]
- [tests/test_data_capture_a6_delayed_pick.py](../../../../../../tests/test_data_capture_a6_delayed_pick.py) — imports consumer [[Reference/Modules/learnloop/teacher/service|learnloop.teacher.service]]
- [tests/test_figure_build_golden.py](../../../../../../tests/test_figure_build_golden.py) — imports consumer [[Reference/Modules/learnloop/teacher/service|learnloop.teacher.service]]

## Modification guidance

- Make changes here when the responsibility remains worker within learnloop.teacher; otherwise move the behavior to its owning boundary.
- Run the directly importing tests below, then the architecture/import-linter checks when imports or public ownership change.

### Regeneration and review checklist

1. Modify [src/learnloop/teacher/worker.py](../../../../../../src/learnloop/teacher/worker.py) and its owning tests.
2. Regenerate [[Module Catalog]] so imports, symbols, source provenance, and test anchors remain current.
3. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_validate.py`.
4. If ownership or workflow behavior changed, update the linked canonical concept or workflow note—not a duplicate explanation here.
