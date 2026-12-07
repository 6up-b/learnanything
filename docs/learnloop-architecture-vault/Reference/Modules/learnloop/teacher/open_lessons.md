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
| Source lines | 231 |
| Owning package | [[Reference/Modules/learnloop/teacher/_package|learnloop.teacher]] |
| Architecture layer | `domain` |
| Refactor status | `ACTIVE` |

## Public API

- `class SessionEnd` ([source](../../../../../../src/learnloop/teacher/open_lessons.py), line 65) — A lesson's session that ended: the lesson's last turn in it (``seq``), when it ended and how.
  - `as_dict(self) -> dict[str, Any]` (line 74; public)
- `lesson_on(lesson: Mapping[str, Any] | None) -> bool` ([source](../../../../../../src/learnloop/teacher/open_lessons.py), line 79) — Whether the lesson leaves partial receipts: opened at the open-lessons tag or later, and still open.
- `may_write(vault: Any, repository: Any, origin: str | None) -> bool` ([source](../../../../../../src/learnloop/teacher/open_lessons.py), line 87) — Whether a partial receipt may be written now (module docstring): the desktop's origin, at the tag, on a writable repository and outside every other transaction.
- `last_activity(connection: Any, lesson_id: str) -> tuple[int, str] | None` ([source](../../../../../../src/learnloop/teacher/open_lessons.py), line 102) — The lesson's last turn's ``seq`` and its last journalled activity: that turn, or the lesson screen's last interval in the foreground when it ended later (the learner still on the lesson after their last action).
- `ended_with_session(session_id: str, ended_at: str) -> EndRule` ([source](../../../../../../src/learnloop/teacher/open_lessons.py), line 137) — The rule for a desktop app session that just ended: a lesson whose last activity falls inside it ended at its end.
- `ended_at_open(connection: Any, lesson_id: str, now: str) -> SessionEnd | None` ([source](../../../../../../src/learnloop/teacher/open_lessons.py), line 180) — The rule when the desktop opens the vault (module docstring).
- `write_at_boundary(vault: Any, repository: Any, *, origin: str | None, rule: EndRule, writer: Callable[..., bool], clock: Clock | None=None, lesson_ids: Iterable[str] | None=None) -> list[str]` ([source](../../../../../../src/learnloop/teacher/open_lessons.py), line 199) — Write, by ``writer(vault, repository, lesson_id, rule=..., origin=..., clock=...)`` (``teacher.service.write_partial_receipt``), the partial receipt of every open lesson (or of ``lesson_ids``) whose session ``rule`` says ended and that landed a node since its last one; returns t…

### Module constants

- `LOG` ([src/learnloop/teacher/open_lessons.py](../../../../../../src/learnloop/teacher/open_lessons.py), line 49)
- `PARTIAL_RECEIPT_VERSION` ([src/learnloop/teacher/open_lessons.py](../../../../../../src/learnloop/teacher/open_lessons.py), line 52)
- `APP_SESSION_ENDED` ([src/learnloop/teacher/open_lessons.py](../../../../../../src/learnloop/teacher/open_lessons.py), line 54)
- `APP_SESSION_ADOPTED` ([src/learnloop/teacher/open_lessons.py](../../../../../../src/learnloop/teacher/open_lessons.py), line 55)
- `LOCAL_DAY_ENDED` ([src/learnloop/teacher/open_lessons.py](../../../../../../src/learnloop/teacher/open_lessons.py), line 56)
- `DESKTOP` ([src/learnloop/teacher/open_lessons.py](../../../../../../src/learnloop/teacher/open_lessons.py), line 58)

### Explicit exports

`__all__` declares:

- `APP_SESSION_ADOPTED`
- `APP_SESSION_ENDED`
- `DESKTOP`
- `LOCAL_DAY_ENDED`
- `PARTIAL_RECEIPT_VERSION`
- `SessionEnd`
- `ended_at_open`
- `ended_with_session`
- `last_activity`
- `lesson_on`
- `may_write`
- `write_at_boundary`

## Internal implementation anchors

- `_table(connection: Any, name: str) -> bool` ([source](../../../../../../src/learnloop/teacher/open_lessons.py), line 97)
- `_stamp(value: Any) -> str | None` ([source](../../../../../../src/learnloop/teacher/open_lessons.py), line 122) — An instant in the ledger's own form (``clock.utc_now_iso``'s), so stamps compare as text in SQL too.
- `_local_date(at: str) -> Any` ([source](../../../../../../src/learnloop/teacher/open_lessons.py), line 132)
- `_holding_session(connection: Any, at: str, now: str) -> tuple[str, str | None, str | None] | None` ([source](../../../../../../src/learnloop/teacher/open_lessons.py), line 155) — The desktop app session holding ``at``: ``(id, its end, how)``, its end being its ``ended_at`` or its adoption away from the desktop by ``now``, whichever came first (None: still open on the record).

## Who imports or calls it

> [!note] Static evidence boundary
> “Calls” below means a direct call through a statically imported name that the AST can resolve. Registry, entry-point, reflection, and string-based dispatch can add runtime consumers.

- [[Reference/Modules/learnloop/teacher/service|learnloop.teacher.service]] — imports `lesson_on`, `module`; statically calls `ended_with_session`, `lesson_on`, `may_write`, `write_at_boundary`
- [[Reference/Modules/learnloop_sidecar/context|learnloop_sidecar.context]] — imports `module`
- [[Reference/Modules/learnloop_sidecar/handlers/sessions|learnloop_sidecar.handlers.sessions]] — imports `module`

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

Static participation evidence comes from [[Reference/Modules/learnloop/teacher/service|learnloop.teacher.service]], [[Reference/Modules/learnloop_sidecar/context|learnloop_sidecar.context]], [[Reference/Modules/learnloop_sidecar/handlers/sessions|learnloop_sidecar.handlers.sessions]].

The workflow notes own end-to-end sequencing; this reference owns only the module-level source map, contracts, and change surface.

## Tests that define behavior

- [tests/teacher_te8a_helpers.py](../../../../../../tests/teacher_te8a_helpers.py) — direct import
- [tests/test_teacher_te8a_boundaries.py](../../../../../../tests/test_teacher_te8a_boundaries.py) — direct import
  - `test_only_the_desktop_writes_a_partial_receipt`
  - `test_the_boundary_entry_points_never_fail_their_caller`
- [tests/test_teacher_te8a_open_lessons.py](../../../../../../tests/test_teacher_te8a_open_lessons.py) — direct import
  - `test_a_lesson_left_open_writes_one_partial_receipt_with_its_landed_node_and_its_check`
  - `test_the_end_of_the_app_session_that_held_the_lesson_ends_its_session_at_that_instant`

## Modification guidance

- Make changes here when the responsibility remains open lessons within learnloop.teacher; otherwise move the behavior to its owning boundary.
- Run the directly importing tests below, then the architecture/import-linter checks when imports or public ownership change.
- Treat `__all__` as an intentional compatibility surface and update consumers and documentation when it changes.

### Regeneration and review checklist

1. Modify [src/learnloop/teacher/open_lessons.py](../../../../../../src/learnloop/teacher/open_lessons.py) and its owning tests.
2. Regenerate [[Module Catalog]] so imports, symbols, source provenance, and test anchors remain current.
3. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_validate.py`.
4. If ownership or workflow behavior changed, update the linked canonical concept or workflow note—not a duplicate explanation here.
