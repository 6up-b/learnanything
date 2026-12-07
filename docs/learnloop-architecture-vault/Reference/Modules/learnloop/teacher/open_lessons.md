---
title: "learnloop.teacher.open_lessons"
type: "module-reference"
status: "current"
refactor_status: "ACTIVE"
version: "1.0.0"
source_path: "src/learnloop/teacher/open_lessons.py"
source_paths:
  - "src/learnloop/teacher/open_lessons.py"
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
  - "learnloop.teacher.open_lessons module"
  - "src/learnloop/teacher/open_lessons.py"
tags:
  - "docs/module"
  - "architecture/reference"
  - "refactor/active"
  - "layer/domain"
  - "package/learnloop-teacher"
---

# `learnloop.teacher.open_lessons`

> [!info] Generated source reference
> Facts in this note are generated from the Python AST and repository tests, at the commit in [[Reference/_generated|Generated Reference Provenance]]. Purpose and change guidance are conservative inferences from those facts. Regenerate with `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_generate.py`; do not hand-edit generated sections.

Up: [[Reference/Modules/learnloop/teacher/_package|learnloop.teacher]] · Root: [[Module Catalog]] · Jump to [[#Public API|API]], [[#Who imports or calls it|callers]], [[#Tests that define behavior|tests]], or [[#Modification guidance|change guidance]].

## Why this module exists

`learnloop.teacher.open_lessons` exists within [[Reference/Modules/learnloop/teacher/_package|learnloop.teacher]] to own the behavior summarized by its module contract: Teacher v2 TE8a: a lesson left open leaves a partial record at each session's end (spec_teacher_v2 §8.3 D, §7.2 step 1; docs/reviews/teacher-te8a.md).

The authoritative system-level explanation remains in [[Architecture Overview]]; this note records where this source module participates rather than restating those concepts.

^module-purpose

## Source facts

| Fact | Value |
|---|---|
| Source | [src/learnloop/teacher/open_lessons.py](../../../../../../src/learnloop/teacher/open_lessons.py) |
| Source lines | 190 |
| Owning package | [[Reference/Modules/learnloop/teacher/_package|learnloop.teacher]] |
| Architecture layer | `domain` |
| Refactor status | `ACTIVE` |

## Public API

- `class SessionEnd` ([source](../../../../../../src/learnloop/teacher/open_lessons.py), line 53) — A lesson's session that ended: the lesson's last turn in it (``seq``), when it ended and how.
  - `as_dict(self) -> dict[str, Any]` (line 62; public)
- `lesson_on(lesson: Mapping[str, Any] | None) -> bool` ([source](../../../../../../src/learnloop/teacher/open_lessons.py), line 67) — Whether the lesson leaves partial receipts: opened at the open-lessons tag or later, and still open.
- `last_activity(connection: Any, lesson_id: str) -> tuple[int, str] | None` ([source](../../../../../../src/learnloop/teacher/open_lessons.py), line 80) — The lesson's last turn's ``seq`` and its last journalled activity: that turn, or the lesson screen's last interval in the foreground when it ended later (the learner still on the lesson after their last action).
- `session_end(connection: Any, lesson_id: str, *, now: str) -> SessionEnd | None` ([source](../../../../../../src/learnloop/teacher/open_lessons.py), line 139) — The lesson's session that ended by ``now`` (module docstring), or None (it may still be going on).
- `notice(vault: Any, repository: Any, *, writer: Callable[..., bool], clock: Clock | None=None, lesson_ids: Iterable[str] | None=None) -> list[str]` ([source](../../../../../../src/learnloop/teacher/open_lessons.py), line 155) — Write the partial receipt of every open lesson (or of ``lesson_ids``) whose session ended and that landed a node since its last one, by ``writer(vault, repository, lesson_id, clock=...)`` (``teacher.service.write_partial_receipt``, which builds it from the lesson's journal; reac…

### Module constants

- `LOG` ([src/learnloop/teacher/open_lessons.py](../../../../../../src/learnloop/teacher/open_lessons.py), line 42)
- `PARTIAL_RECEIPT_VERSION` ([src/learnloop/teacher/open_lessons.py](../../../../../../src/learnloop/teacher/open_lessons.py), line 45)
- `APP_SESSION_ENDED` ([src/learnloop/teacher/open_lessons.py](../../../../../../src/learnloop/teacher/open_lessons.py), line 47)
- `APP_SESSION_ADOPTED` ([src/learnloop/teacher/open_lessons.py](../../../../../../src/learnloop/teacher/open_lessons.py), line 48)
- `LOCAL_DAY_ENDED` ([src/learnloop/teacher/open_lessons.py](../../../../../../src/learnloop/teacher/open_lessons.py), line 49)

### Explicit exports

`__all__` declares:

- `APP_SESSION_ADOPTED`
- `APP_SESSION_ENDED`
- `LOCAL_DAY_ENDED`
- `PARTIAL_RECEIPT_VERSION`
- `SessionEnd`
- `last_activity`
- `lesson_on`
- `notice`
- `session_end`

## Internal implementation anchors

- `_table(connection: Any, name: str) -> bool` ([source](../../../../../../src/learnloop/teacher/open_lessons.py), line 75)
- `_stamp(value: Any) -> str | None` ([source](../../../../../../src/learnloop/teacher/open_lessons.py), line 100) — An instant in the ledger's own form (``clock.utc_now_iso``'s), so stamps compare as text in SQL too.
- `_app_session_end(connection: Any, at: str, now: str) -> tuple[str, str, str] | None` ([source](../../../../../../src/learnloop/teacher/open_lessons.py), line 110) — ``(ended at, how, session id)`` when the desktop app session holding ``at`` has a recorded end by ``now``: its ``ended_at``, or its adoption away from the desktop (the lesson screen is the desktop's).
- `_local_date(at: str) -> Any` ([source](../../../../../../src/learnloop/teacher/open_lessons.py), line 134)

## Who imports or calls it

> [!note] Static evidence boundary
> “Calls” below means a direct call through a statically imported name that the AST can resolve. Registry, entry-point, reflection, and string-based dispatch can add runtime consumers.

- [[Reference/Modules/learnloop/teacher/service|learnloop.teacher.service]] — imports `module`; statically calls `lesson_on`, `notice`, `session_end`

## Dependencies

### LearnLoop dependencies

- [[Reference/Modules/learnloop/algorithm_versions|learnloop.algorithm_versions]] — imports `open_lessons_on`; calls `open_lessons_on`
- [[Reference/Modules/learnloop/clock|learnloop.clock]] — imports `Clock`, `parse_utc`; calls `parse_utc`

### Platform and third-party dependencies

- Standard library: `__future__`, `collections`, `dataclasses`, `logging`, `typing`
- Third party: none imported directly

## Larger workflow participation

Use this module in context through:

- [[Initialize a Vault]]
- [[Start a Learning Cycle]]

Static participation evidence comes from [[Reference/Modules/learnloop/teacher/service|learnloop.teacher.service]].

The workflow notes own end-to-end sequencing; this reference owns only the module-level source map, contracts, and change surface.

## Tests that define behavior

- [tests/test_teacher_te8a_open_lessons.py](../../../../../../tests/test_teacher_te8a_open_lessons.py) — direct import
  - `test_a_lesson_left_open_writes_one_partial_receipt_with_its_landed_node_and_its_check`
  - `test_an_app_session_that_ended_ends_the_lessons_session_at_its_end`

## Modification guidance

- Make changes here when the responsibility remains open lessons within learnloop.teacher; otherwise move the behavior to its owning boundary.
- Run the directly importing tests below, then the architecture/import-linter checks when imports or public ownership change.
- Treat `__all__` as an intentional compatibility surface and update consumers and documentation when it changes.

### Regeneration and review checklist

1. Modify [src/learnloop/teacher/open_lessons.py](../../../../../../src/learnloop/teacher/open_lessons.py) and its owning tests.
2. Regenerate [[Module Catalog]] so imports, symbols, source provenance, and test anchors remain current.
3. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_validate.py`.
4. If ownership or workflow behavior changed, update the linked canonical concept or workflow note—not a duplicate explanation here.
