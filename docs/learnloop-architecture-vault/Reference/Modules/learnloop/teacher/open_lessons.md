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
| Source lines | 263 |
| Owning package | [[Reference/Modules/learnloop/teacher/_package|learnloop.teacher]] |
| Architecture layer | `domain` |
| Refactor status | `ACTIVE` |

## Public API

- `class SessionEnd` ([source](../../../../../../src/learnloop/teacher/open_lessons.py), line 80) — A lesson's sitting that ended: the lesson's last turn in it (``seq``), when it ended and how.
  - `as_dict(self) -> dict[str, Any]` (line 89; public)
- `class Boundary` ([source](../../../../../../src/learnloop/teacher/open_lessons.py), line 95) — One desktop boundary: its kind, the lessons it is told are being continued, and this process's live app session (at a vault open: the session this process itself started, if any).
- `lesson_on(lesson: Mapping[str, Any] | None) -> bool` ([source](../../../../../../src/learnloop/teacher/open_lessons.py), line 104) — Whether the lesson leaves partial receipts: opened at the open-lessons tag or later, and still open.
- `may_write(vault: Any, repository: Any, origin: str | None) -> bool` ([source](../../../../../../src/learnloop/teacher/open_lessons.py), line 112) — Whether a partial receipt may be written now (module docstring): the desktop's origin, at the tag, on a writable repository and outside every other transaction.
- `holding_session_id(connection: Any) -> str | None` ([source](../../../../../../src/learnloop/teacher/open_lessons.py), line 127) — The desktop app session open now (a lesson turn written now belongs to it), or None.
- `class Activity` ([source](../../../../../../src/learnloop/teacher/open_lessons.py), line 136) — A lesson's activity as the journal records it: its last turn, its last activity, its holding app session.
- `last_activity(connection: Any, lesson_id: str) -> Activity | None` ([source](../../../../../../src/learnloop/teacher/open_lessons.py), line 144) — The lesson's last turn's ``seq``, its last journalled activity (that turn, or the lesson screen's last foreground interval when it ended later) and the app session its latest turn names.
- `sitting_ended(connection: Any, lesson_id: str, now: str, boundary: Boundary) -> SessionEnd | None` ([source](../../../../../../src/learnloop/teacher/open_lessons.py), line 202) — When the lesson's sitting ended, read at ``boundary`` (module docstring), or None (it may still be going on).
- `write_at_boundary(vault: Any, repository: Any, *, origin: str | None, boundary: Boundary, writer: Callable[..., bool], clock: Clock | None=None, lesson_ids: Iterable[str] | None=None) -> list[str]` ([source](../../../../../../src/learnloop/teacher/open_lessons.py), line 230) — Write, by ``writer(vault, repository, lesson_id, boundary=..., origin=..., clock=...)`` (``teacher.service.write_partial_receipt``), the partial receipt of every open lesson opened at the tag (or of ``lesson_ids``) whose sitting ``boundary`` says ended and that landed a node sin…

### Module constants

- `LOG` ([src/learnloop/teacher/open_lessons.py](../../../../../../src/learnloop/teacher/open_lessons.py), line 60)
- `PARTIAL_RECEIPT_VERSION` ([src/learnloop/teacher/open_lessons.py](../../../../../../src/learnloop/teacher/open_lessons.py), line 63)
- `APP_SESSION_ENDED` ([src/learnloop/teacher/open_lessons.py](../../../../../../src/learnloop/teacher/open_lessons.py), line 65)
- `APP_SESSION_ADOPTED` ([src/learnloop/teacher/open_lessons.py](../../../../../../src/learnloop/teacher/open_lessons.py), line 66)
- `APP_SESSION_ABANDONED` ([src/learnloop/teacher/open_lessons.py](../../../../../../src/learnloop/teacher/open_lessons.py), line 67)
- `LOCAL_DAY_ENDED` ([src/learnloop/teacher/open_lessons.py](../../../../../../src/learnloop/teacher/open_lessons.py), line 68)
- `DESKTOP` ([src/learnloop/teacher/open_lessons.py](../../../../../../src/learnloop/teacher/open_lessons.py), line 70)
- `APP_SESSION_REF` ([src/learnloop/teacher/open_lessons.py](../../../../../../src/learnloop/teacher/open_lessons.py), line 72)
- `AT_SESSION_END` ([src/learnloop/teacher/open_lessons.py](../../../../../../src/learnloop/teacher/open_lessons.py), line 74)
- `AT_OPEN` ([src/learnloop/teacher/open_lessons.py](../../../../../../src/learnloop/teacher/open_lessons.py), line 75)
- `AT_NEW_DAY` ([src/learnloop/teacher/open_lessons.py](../../../../../../src/learnloop/teacher/open_lessons.py), line 76)

### Explicit exports

`__all__` declares:

- `APP_SESSION_ABANDONED`
- `APP_SESSION_ADOPTED`
- `APP_SESSION_ENDED`
- `APP_SESSION_REF`
- `AT_NEW_DAY`
- `AT_OPEN`
- `AT_SESSION_END`
- `Activity`
- `Boundary`
- `DESKTOP`
- `LOCAL_DAY_ENDED`
- `PARTIAL_RECEIPT_VERSION`
- `SessionEnd`
- `holding_session_id`
- `last_activity`
- `lesson_on`
- `may_write`
- `sitting_ended`
- `write_at_boundary`

## Internal implementation anchors

- `_table(connection: Any, name: str) -> bool` ([source](../../../../../../src/learnloop/teacher/open_lessons.py), line 122)
- `_stamp(value: Any) -> str | None` ([source](../../../../../../src/learnloop/teacher/open_lessons.py), line 170) — An instant in the ledger's own form (``clock.utc_now_iso``'s), so stamps compare as text in SQL too.
- `_local_date(at: str) -> Any` ([source](../../../../../../src/learnloop/teacher/open_lessons.py), line 180)
- `_session_end(connection: Any, session_id: str, now: str) -> tuple[str, str] | None` ([source](../../../../../../src/learnloop/teacher/open_lessons.py), line 185) — The recorded end of an app session by ``now``: ``(when, how)``, its ``ended_at`` or its adoption away from the desktop, whichever came first; None while it is open on the record.

## Who imports or calls it

> [!note] Static evidence boundary
> “Calls” below means a direct call through a statically imported name that the AST can resolve. Registry, entry-point, reflection, and string-based dispatch can add runtime consumers.

- [[Reference/Modules/learnloop/teacher/service|learnloop.teacher.service]] — imports `lesson_on`, `module`; statically calls `Boundary`, `holding_session_id`, `lesson_on`, `may_write`, `sitting_ended`, `write_at_boundary`
- [[Reference/Modules/learnloop_sidecar/context|learnloop_sidecar.context]] — imports `module`
- [[Reference/Modules/learnloop_sidecar/handlers/daily_plan|learnloop_sidecar.handlers.daily_plan]] — imports `module`
- [[Reference/Modules/learnloop_sidecar/handlers/sessions|learnloop_sidecar.handlers.sessions]] — imports `module`

## Dependencies

### LearnLoop dependencies

- [[Reference/Modules/learnloop/algorithm_versions|learnloop.algorithm_versions]] — imports `open_lessons_on`; calls `open_lessons_on`
- [[Reference/Modules/learnloop/clock|learnloop.clock]] — imports `Clock`, `parse_utc`; calls `parse_utc`

### Platform and third-party dependencies

- Standard library: `__future__`, `collections`, `dataclasses`, `json`, `logging`, `typing`
- Third party: none imported directly

## Larger workflow participation

Use this module in context through:

- [[Initialize a Vault]]
- [[Start a Learning Cycle]]

Static participation evidence comes from [[Reference/Modules/learnloop/teacher/service|learnloop.teacher.service]], [[Reference/Modules/learnloop_sidecar/context|learnloop_sidecar.context]], [[Reference/Modules/learnloop_sidecar/handlers/daily_plan|learnloop_sidecar.handlers.daily_plan]], [[Reference/Modules/learnloop_sidecar/handlers/sessions|learnloop_sidecar.handlers.sessions]].

The workflow notes own end-to-end sequencing; this reference owns only the module-level source map, contracts, and change surface.

## Tests that define behavior

- [tests/teacher_te8a_helpers.py](../../../../../../tests/teacher_te8a_helpers.py) — direct import
- [tests/test_teacher_te8a_boundaries.py](../../../../../../tests/test_teacher_te8a_boundaries.py) — direct import
  - `test_only_the_desktop_writes_a_partial_receipt`
  - `test_the_boundary_entry_points_never_fail_their_caller`
- [tests/test_teacher_te8a_open_lessons.py](../../../../../../tests/test_teacher_te8a_open_lessons.py) — direct import
  - `test_a_lesson_left_open_writes_one_partial_receipt_with_its_landed_node_and_its_check`
- [tests/test_teacher_te8a_sittings.py](../../../../../../tests/test_teacher_te8a_sittings.py) — direct import
  - `test_a_crash_leftover_is_recovered_at_the_desktops_next_opening_even_days_later`
  - `test_a_desktop_left_running_reconciles_at_its_first_plan_build_of_a_new_day`
  - `test_a_lesson_active_today_is_not_reconciled_on_a_new_day`
  - `test_a_lesson_turn_records_the_desktop_session_that_holds_it`
  - `test_a_session_end_receipts_the_lesson_at_its_own_last_activity`
  - `test_sessions_the_phone_ended_or_adopted_are_swept_at_the_next_desktop_boundary`

## Modification guidance

- Make changes here when the responsibility remains open lessons within learnloop.teacher; otherwise move the behavior to its owning boundary.
- Run the directly importing tests below, then the architecture/import-linter checks when imports or public ownership change.
- Treat `__all__` as an intentional compatibility surface and update consumers and documentation when it changes.

### Regeneration and review checklist

1. Modify [src/learnloop/teacher/open_lessons.py](../../../../../../src/learnloop/teacher/open_lessons.py) and its owning tests.
2. Regenerate [[Module Catalog]] so imports, symbols, source provenance, and test anchors remain current.
3. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_validate.py`.
4. If ownership or workflow behavior changed, update the linked canonical concept or workflow note—not a duplicate explanation here.
