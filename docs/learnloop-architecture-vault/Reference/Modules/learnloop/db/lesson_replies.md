---
title: "learnloop.db.lesson_replies"
type: "module-reference"
status: "current"
refactor_status: "ACTIVE"
version: "1.0.0"
source_path: "src/learnloop/db/lesson_replies.py"
source_paths:
  - "src/learnloop/db/lesson_replies.py"
generated: true
generated_at: "2026-11-02"
package: "learnloop.db"
layer: "infrastructure"
concepts:
  - "State and Persistence"
  - "Architecture Overview"
workflows:
  - "Inspect Persistent State"
  - "Doctor Migrations and Recovery"
aliases:
  - "learnloop.db.lesson_replies module"
  - "src/learnloop/db/lesson_replies.py"
tags:
  - "docs/module"
  - "architecture/reference"
  - "refactor/active"
  - "layer/infrastructure"
  - "package/learnloop-db"
---

# `learnloop.db.lesson_replies`

> [!info] Generated source reference
> Facts in this note are generated from the Python AST and repository tests, at the commit in [[Reference/_generated|Generated Reference Provenance]]. Purpose and change guidance are conservative inferences from those facts. Regenerate with `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_generate.py`; do not hand-edit generated sections.

Up: [[Reference/Modules/learnloop/db/_package|learnloop.db]] · Root: [[Module Catalog]] · Jump to [[#Public API|API]], [[#Who imports or calls it|callers]], [[#Tests that define behavior|tests]], or [[#Modification guidance|change guidance]].

## Why this module exists

`learnloop.db.lesson_replies` exists within [[Reference/Modules/learnloop/db/_package|learnloop.db]] to own the behavior summarized by its module contract: Whether the learner has had a lesson's reply in front of them: the "opened through" read.

The authoritative system-level explanation remains in [[State and Persistence]], [[Architecture Overview]]; this note records where this source module participates rather than restating those concepts.

^module-purpose

## Source facts

| Fact | Value |
|---|---|
| Source | [src/learnloop/db/lesson_replies.py](../../../../../../src/learnloop/db/lesson_replies.py) |
| Source lines | 234 |
| Owning package | [[Reference/Modules/learnloop/db/_package|learnloop.db]] |
| Architecture layer | `infrastructure` |
| Refactor status | `ACTIVE` |

## Public API

- `is_display(turn: Mapping[str, Any]) -> bool` ([source](../../../../../../src/learnloop/db/lesson_replies.py), line 51) — Whether a lesson turn is output the screen shows the learner (an accepted teacher turn, or a display action).
- `lesson_capabilities(lesson: Mapping[str, Any], turns: Sequence[Mapping[str, Any]]) -> frozenset[str]` ([source](../../../../../../src/learnloop/db/lesson_replies.py), line 60) — The lesson's tools: the capabilities saved on it, or for an older lesson the accepted teacher turn's flags (an interrupted open has only its brief version as evidence of the questions it may ask).
- `lesson_of(basis: Any) -> str | None` ([source](../../../../../../src/learnloop/db/lesson_replies.py), line 80) — The lesson a reveal row's basis names, or None when it is not a lesson's display.
- `instant(stamp: Any) -> datetime | None` ([source](../../../../../../src/learnloop/db/lesson_replies.py), line 90) — A stored stamp (any ISO form, either precision) as an instant, or None when it cannot be read.
- `opened_through(intervals: Iterable[Mapping[str, Any]], at: Any) -> datetime | None` ([source](../../../../../../src/learnloop/db/lesson_replies.py), line 131) — The latest moment up to ``at`` at which the lesson screen was in the foreground with input: over the foreground intervals that started within ``at`` (:func:`_asked`), the latest of their ends (each cut at ``at``'s boundary); None when there is none.
- `not_opened(stamp: Any, opened: datetime | None, at: Any) -> bool` ([source](../../../../../../src/learnloop/db/lesson_replies.py), line 152) — Whether a display stamped ``stamp`` was saved after the lesson was last in front of the learner (``opened``, :func:`opened_through` at ``at``), as of ``at``.
- `class Opening` ([source](../../../../../../src/learnloop/db/lesson_replies.py), line 167) — One lesson as of an instant: whether its screen records intervals (``judged``), and when it was last in front of the learner (None: never, as far as the intervals show).
  - `unopened(self, stamp: Any, at: Any) -> bool` (line 174; public) — Whether a display of this lesson stamped ``stamp`` is not opened as of ``at`` (never, when not judged).
- `opening(connection: sqlite3.Connection, lesson_ids: Iterable[str], at: Any) -> dict[str, Opening]` ([source](../../../../../../src/learnloop/db/lesson_replies.py), line 194) — Each lesson's :class:`Opening` as of ``at``: its capability, then its foreground intervals folded by :func:`opened_through`.
- `new_reply(connection: sqlite3.Connection, lesson_id: str, at: Any) -> bool | None` ([source](../../../../../../src/learnloop/db/lesson_replies.py), line 216) — Whether the lesson's latest display was saved after the lesson was last in front of the learner, as of ``at``; None when the lesson is not judged.

### Module constants

- `DISPLAY_ACTIONS` ([src/learnloop/db/lesson_replies.py](../../../../../../src/learnloop/db/lesson_replies.py), line 40)
- `TEACHER_TURN` ([src/learnloop/db/lesson_replies.py](../../../../../../src/learnloop/db/lesson_replies.py), line 44)
- `LESSON_BASIS_PREFIX` ([src/learnloop/db/lesson_replies.py](../../../../../../src/learnloop/db/lesson_replies.py), line 46)
- `_SECOND` ([src/learnloop/db/lesson_replies.py](../../../../../../src/learnloop/db/lesson_replies.py), line 48)
- `NOT_JUDGED` ([src/learnloop/db/lesson_replies.py](../../../../../../src/learnloop/db/lesson_replies.py), line 180)

### Explicit exports

`__all__` declares:

- `DISPLAY_ACTIONS`
- `LESSON_BASIS_PREFIX`
- `NOT_JUDGED`
- `Opening`
- `instant`
- `is_display`
- `lesson_capabilities`
- `lesson_of`
- `new_reply`
- `not_opened`
- `opened_through`
- `opening`

## Internal implementation anchors

- `_display_moment(stamp: Any) -> datetime | None` ([source](../../../../../../src/learnloop/db/lesson_replies.py), line 101)
- `class _Asked` ([source](../../../../../../src/learnloop/db/lesson_replies.py), line 107) — The instant a read is asked about, with whether a stamp at ``until`` itself is inside it.
- `_asked(at: Any) -> _Asked | None` ([source](../../../../../../src/learnloop/db/lesson_replies.py), line 117) — A stamp written with a fraction of a second (``…:10.000Z``) is that exact instant, included.
- `_intervals_present(connection: sqlite3.Connection) -> bool` ([source](../../../../../../src/learnloop/db/lesson_replies.py), line 183)
- `_judged(connection: sqlite3.Connection, lesson: Mapping[str, Any]) -> bool` ([source](../../../../../../src/learnloop/db/lesson_replies.py), line 188)

## Who imports or calls it

> [!note] Static evidence boundary
> “Calls” below means a direct call through a statically imported name that the AST can resolve. Registry, entry-point, reflection, and string-based dispatch can add runtime consumers.

- [[Reference/Modules/learnloop/attempts/delayed_check_exposure|learnloop.attempts.delayed_check_exposure]] — imports `module`; statically calls `lesson_of`, `opening`
- [[Reference/Modules/learnloop/attempts/lesson_priming|learnloop.attempts.lesson_priming]] — imports `module`; statically calls `lesson_of`, `opening`
- [[Reference/Modules/learnloop/scheduling/lesson_delayed_serve|learnloop.scheduling.lesson_delayed_serve]] — imports `module`
- [[Reference/Modules/learnloop/teacher/contracts|learnloop.teacher.contracts]] — imports `module`; statically calls `lesson_capabilities`
- [[Reference/Modules/learnloop/teacher/lesson_reply_report|learnloop.teacher.lesson_reply_report]] — imports `module`; statically calls `Opening`, `instant`, `is_display`, `lesson_of`, `opened_through`, `opening`
- [[Reference/Modules/learnloop/teacher/service|learnloop.teacher.service]] — imports `module`; statically calls `is_display`, `new_reply`

## Dependencies

### LearnLoop dependencies

- [[Reference/Modules/learnloop/clock|learnloop.clock]] — imports `parse_utc`; calls `parse_utc`
- [[Reference/Modules/learnloop/db/stores/lessons|learnloop.db.stores.lessons]] — imports `module`; calls `lesson`, `turns`

### Platform and third-party dependencies

- Standard library: `__future__`, `collections`, `dataclasses`, `datetime`, `sqlite3`, `typing`
- Third party: none imported directly

## Larger workflow participation

Use this module in context through:

- [[Inspect Persistent State]]
- [[Doctor Migrations and Recovery]]

Static participation evidence comes from [[Reference/Modules/learnloop/attempts/delayed_check_exposure|learnloop.attempts.delayed_check_exposure]], [[Reference/Modules/learnloop/attempts/lesson_priming|learnloop.attempts.lesson_priming]], [[Reference/Modules/learnloop/scheduling/lesson_delayed_serve|learnloop.scheduling.lesson_delayed_serve]], [[Reference/Modules/learnloop/teacher/contracts|learnloop.teacher.contracts]], [[Reference/Modules/learnloop/teacher/lesson_reply_report|learnloop.teacher.lesson_reply_report]] and 1 more.

The workflow notes own end-to-end sequencing; this reference owns only the module-level source map, contracts, and change surface.

## Tests that define behavior

- [tests/test_check_end_records.py](../../../../../../tests/test_check_end_records.py) — direct import
  - `test_a_failed_read_for_the_record_records_the_error_and_the_end_stands`
- [tests/test_lesson_replies.py](../../../../../../tests/test_lesson_replies.py) — direct import
  - `test_a_failing_new_reply_read_leaves_todays_cards`
  - `test_a_lesson_without_episodes_is_not_judged`
  - `test_a_teacher_turn_that_was_not_accepted_is_no_display`
  - `test_a_whole_second_moment_ends_before_the_next_second_and_a_precise_one_at_itself`
  - `test_an_idle_or_hidden_interval_never_opens_a_lesson`
  - `test_an_interval_ending_inside_the_replys_second_counts_as_opened`
  - `test_an_interval_ending_just_before_the_replys_second_does_not`
  - `test_an_interval_starting_after_the_moment_proves_nothing`
  - `test_an_older_lesson_is_judged_through_its_accepted_turns_capabilities`
  - `test_every_lesson_turn_action_is_classified_as_a_display_or_not`
  - `test_stamps_are_compared_as_instants_not_as_text`
  - `test_the_latest_display_decides_a_new_reply_and_bookkeeping_turns_do_not`
- [tests/test_lesson_reply_priming.py](../../../../../../tests/test_lesson_reply_priming.py) — direct import
  - `test_a_failed_opening_read_records_unknown_and_the_answer_is_still_recorded`
  - `test_a_failing_read_never_fails_the_serve_or_the_re_read`
- [tests/test_lesson_reply_report.py](../../../../../../tests/test_lesson_reply_report.py) — direct import
  - `test_a_turn_range_is_answered_from_its_extremes_exactly`
  - `test_opened_through_for_many_instants_is_the_definitions_answer`

## Modification guidance

- Change persistence mechanics or the owning table-family API here. Schema changes must include a migration, an explicit table role, and rebuild/compatibility review.
- Run the directly importing tests below, then the architecture/import-linter checks when imports or public ownership change.
- Treat `__all__` as an intentional compatibility surface and update consumers and documentation when it changes.

### Regeneration and review checklist

1. Modify [src/learnloop/db/lesson_replies.py](../../../../../../src/learnloop/db/lesson_replies.py) and its owning tests.
2. Regenerate [[Module Catalog]] so imports, symbols, source provenance, and test anchors remain current.
3. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_validate.py`.
4. If ownership or workflow behavior changed, update the linked canonical concept or workflow note—not a duplicate explanation here.
