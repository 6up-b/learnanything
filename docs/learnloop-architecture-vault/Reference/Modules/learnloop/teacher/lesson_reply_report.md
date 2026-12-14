---
title: "learnloop.teacher.lesson_reply_report"
type: "module-reference"
status: "current"
refactor_status: "ACTIVE"
version: "1.0.0"
source_path: "src/learnloop/teacher/lesson_reply_report.py"
source_paths:
  - "src/learnloop/teacher/lesson_reply_report.py"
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
  - "learnloop.teacher.lesson_reply_report module"
  - "src/learnloop/teacher/lesson_reply_report.py"
tags:
  - "docs/module"
  - "architecture/reference"
  - "refactor/active"
  - "layer/domain"
  - "package/learnloop-teacher"
---

# `learnloop.teacher.lesson_reply_report`

> [!info] Generated source reference
> Facts in this note are generated from the Python AST and repository tests, at the commit in [[Reference/_generated|Generated Reference Provenance]]. Purpose and change guidance are conservative inferences from those facts. Regenerate with `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_generate.py`; do not hand-edit generated sections.

Up: [[Reference/Modules/learnloop/teacher/_package|learnloop.teacher]] · Root: [[Module Catalog]] · Jump to [[#Public API|API]], [[#Who imports or calls it|callers]], [[#Tests that define behavior|tests]], or [[#Modification guidance|change guidance]].

## Why this module exists

`learnloop.teacher.lesson_reply_report` exists within [[Reference/Modules/learnloop/teacher/_package|learnloop.teacher]] to own the behavior summarized by its module contract: Lesson replies the learner had not opened: the answers they made count as practice, and the checks on your own they ended before any answer.

The authoritative system-level explanation remains in [[Architecture Overview]]; this note records where this source module participates rather than restating those concepts.

^module-purpose

## Source facts

| Fact | Value |
|---|---|
| Source | [src/learnloop/teacher/lesson_reply_report.py](../../../../../../src/learnloop/teacher/lesson_reply_report.py) |
| Source lines | 823 |
| Owning package | [[Reference/Modules/learnloop/teacher/_package|learnloop.teacher]] |
| Architecture layer | `domain` |
| Refactor status | `ACTIVE` |

## Public API

- `class Openings` ([source](../../../../../../src/learnloop/teacher/lesson_reply_report.py), line 133) — Each lesson's :class:`LR.Opening` at any instant, from its foreground intervals read once.
  - `__init__(self, judged: Mapping[str, bool], intervals: Mapping[str, Iterable[tuple[Any, Any]]], cost: Counter | None=None) -> None` (line 143; internal)
  - `judged(self, lesson: str) -> bool` (line 165; public)
  - `at(self, lesson: str, instant: Any) -> LR.Opening` (line 168; public)
  - `for_rows(self, rows: Iterable[Any], instant: Any) -> dict[str, LR.Opening]` (line 189; public)
- `live_door(origin: Any, attempt_type: Any, surface: Any) -> bool` ([source](../../../../../../src/learnloop/teacher/lesson_reply_report.py), line 198) — Whether an attempt was written by a door a learner answers through (see the codes above).
- `attempt_class(payload: Mapping[str, Any] | None, *, exposed_at_answer: bool) -> tuple[str, tuple[str, ...]]` ([source](../../../../../../src/learnloop/teacher/lesson_reply_report.py), line 204) — One primed live attempt's class and, when decided, the lessons named (pure).
- `class Rows` ([source](../../../../../../src/learnloop/teacher/lesson_reply_report.py), line 235) — The rows and checks the records name, read by id: ledger rows, verdict stand-ins (``(display kind, basis)``), other lessons' checks (``(lesson, created_at)``).
- `branch_without_unopened(name: str, ids: Sequence[str], overflow: int, rows: Rows, openings: Openings, at: Any) -> tuple[str, frozenset[str]]` ([source](../../../../../../src/learnloop/teacher/lesson_reply_report.py), line 252) — Whether a branch of the delayed checks' exposure rule that held still holds without the lesson rows (or, for re-teaching, other lessons' checks) not opened as of ``at``: ``holds``, ``gone`` (with the ids removed), or the reason it cannot be said.
- `exposure_class(facts: Mapping[str, Any], rows: Rows, openings: Openings) -> str` ([source](../../../../../../src/learnloop/teacher/lesson_reply_report.py), line 306) — An end the worker, a door or the serving build recorded (pure): the deciding branch without the unopened rows, then whether it decided alone (the record's ``decided_alone``; when false, each branch that also held asked the same question, so a branch held only through the same re…
- `class Turns` ([source](../../../../../../src/learnloop/teacher/lesson_reply_report.py), line 339) — A lesson's turns, by seq: ``(seq, display, created_at)``.
  - `between(self, after: Any, through: Any) -> list[tuple[int, bool, str]]` (line 344; public)
- `publication_class(facts: Mapping[str, Any], turns: Turns, opening: LR.Opening, at: Any) -> str` ([source](../../../../../../src/learnloop/teacher/lesson_reply_report.py), line 362) — A claimed check never published because its lesson's journal moved (pure).
- `screen_class(facts: Mapping[str, Any], turns: Turns, opening: LR.Opening, at: Any) -> str` ([source](../../../../../../src/learnloop/teacher/lesson_reply_report.py), line 384) — A question its screen refused (pure).
- `standing(item: str, at: str, rows: Sequence[SE.RevealRow]) -> bool` ([source](../../../../../../src/learnloop/teacher/lesson_reply_report.py), line 398) — The cold lane's withdrawal for an answer shown: submit's exposure primes the item and no lapse of time clears it.
- `cold_lane_class(item: str | None, at: Any, ids: Sequence[str], overflow: int, rows: Rows, openings: Openings) -> str` ([source](../../../../../../src/learnloop/teacher/lesson_reply_report.py), line 406) — A repair cold retry or a certification probe withdrawn because its answer was shown (pure): the decision's rows again, as submit's exposure reads them at the decision's instant, without the lesson rows not opened then.
- `before_any_attempt(first_attempt: str | None, end: Any) -> str | None` ([source](../../../../../../src/learnloop/teacher/lesson_reply_report.py), line 433) — ``None`` when no attempt came on the check's item between its start and its end; ``answered_first`` when one did; ``same_second`` when the first came in the end's own second (which came first cannot be told).
- `class End` ([source](../../../../../../src/learnloop/teacher/lesson_reply_report.py), line 449) — One ended check, before attribution.
- `classify(end: End, *, first_attempt: str | None, rows: Rows, openings: Openings, turns: Mapping[str, Turns]) -> str` ([source](../../../../../../src/learnloop/teacher/lesson_reply_report.py), line 668) — An end's class (pure): what its own row decides; then "before any answer"; then its record.
- `report(repository: Any, *, cost: Counter | None=None) -> dict[str, Any]` ([source](../../../../../../src/learnloop/teacher/lesson_reply_report.py), line 786) — Both counters per month, and their lines.

### Module constants

- `ENDS_CTE` ([src/learnloop/teacher/lesson_reply_report.py](../../../../../../src/learnloop/teacher/lesson_reply_report.py), line 55)
- `GENERATED_ENDS` ([src/learnloop/teacher/lesson_reply_report.py](../../../../../../src/learnloop/teacher/lesson_reply_report.py), line 71)
- `EVIDENCE_CLASSES` ([src/learnloop/teacher/lesson_reply_report.py](../../../../../../src/learnloop/teacher/lesson_reply_report.py), line 75)
- `LIVE_ORIGIN` ([src/learnloop/teacher/lesson_reply_report.py](../../../../../../src/learnloop/teacher/lesson_reply_report.py), line 84)
- `NOT_LIVE_ATTEMPT_TYPES` ([src/learnloop/teacher/lesson_reply_report.py](../../../../../../src/learnloop/teacher/lesson_reply_report.py), line 85)
- `NOT_LIVE_SURFACES` ([src/learnloop/teacher/lesson_reply_report.py](../../../../../../src/learnloop/teacher/lesson_reply_report.py), line 86)
- `ATTEMPT_CLASSES` ([src/learnloop/teacher/lesson_reply_report.py](../../../../../../src/learnloop/teacher/lesson_reply_report.py), line 88)
- `BY_REPLY` ([src/learnloop/teacher/lesson_reply_report.py](../../../../../../src/learnloop/teacher/lesson_reply_report.py), line 91)
- `BY_REPLY_OTHERS_SAME` ([src/learnloop/teacher/lesson_reply_report.py](../../../../../../src/learnloop/teacher/lesson_reply_report.py), line 93)
- `BY_REPLY_NOT_ALONE` ([src/learnloop/teacher/lesson_reply_report.py](../../../../../../src/learnloop/teacher/lesson_reply_report.py), line 95)
- `BY_REPLY_ALONE_UNKNOWN` ([src/learnloop/teacher/lesson_reply_report.py](../../../../../../src/learnloop/teacher/lesson_reply_report.py), line 96)
- `NOT_BY_REPLY` ([src/learnloop/teacher/lesson_reply_report.py](../../../../../../src/learnloop/teacher/lesson_reply_report.py), line 97)
- `JOURNAL_ADVANCED` ([src/learnloop/teacher/lesson_reply_report.py](../../../../../../src/learnloop/teacher/lesson_reply_report.py), line 99)
- `SCREEN_SAME_UNOPENED` ([src/learnloop/teacher/lesson_reply_report.py](../../../../../../src/learnloop/teacher/lesson_reply_report.py), line 100)
- `SCREEN_SAME_OPENED` ([src/learnloop/teacher/lesson_reply_report.py](../../../../../../src/learnloop/teacher/lesson_reply_report.py), line 101)
- `SCREEN_SAME_UNKNOWN` ([src/learnloop/teacher/lesson_reply_report.py](../../../../../../src/learnloop/teacher/lesson_reply_report.py), line 102)
- `SCREEN_DIFFERENT` ([src/learnloop/teacher/lesson_reply_report.py](../../../../../../src/learnloop/teacher/lesson_reply_report.py), line 103)
- `SCREEN_UNKNOWN` ([src/learnloop/teacher/lesson_reply_report.py](../../../../../../src/learnloop/teacher/lesson_reply_report.py), line 104)
- `UNKNOWN` ([src/learnloop/teacher/lesson_reply_report.py](../../../../../../src/learnloop/teacher/lesson_reply_report.py), line 105)
- `NO_RECORD` ([src/learnloop/teacher/lesson_reply_report.py](../../../../../../src/learnloop/teacher/lesson_reply_report.py), line 106)
- `ANSWERED_FIRST` ([src/learnloop/teacher/lesson_reply_report.py](../../../../../../src/learnloop/teacher/lesson_reply_report.py), line 107)
- `SAME_SECOND` ([src/learnloop/teacher/lesson_reply_report.py](../../../../../../src/learnloop/teacher/lesson_reply_report.py), line 108)
- `AT_ANSWER` ([src/learnloop/teacher/lesson_reply_report.py](../../../../../../src/learnloop/teacher/lesson_reply_report.py), line 109)
- `CHECK_CLASSES` ([src/learnloop/teacher/lesson_reply_report.py](../../../../../../src/learnloop/teacher/lesson_reply_report.py), line 110)
- `NOT_JUDGED` ([src/learnloop/teacher/lesson_reply_report.py](../../../../../../src/learnloop/teacher/lesson_reply_report.py), line 115)
- `STAND_IN` ([src/learnloop/teacher/lesson_reply_report.py](../../../../../../src/learnloop/teacher/lesson_reply_report.py), line 116)
- `IDS_OVERFLOWED` ([src/learnloop/teacher/lesson_reply_report.py](../../../../../../src/learnloop/teacher/lesson_reply_report.py), line 117)
- `UNREADABLE` ([src/learnloop/teacher/lesson_reply_report.py](../../../../../../src/learnloop/teacher/lesson_reply_report.py), line 118)
- `NOT_REPRODUCED` ([src/learnloop/teacher/lesson_reply_report.py](../../../../../../src/learnloop/teacher/lesson_reply_report.py), line 119)
- `UNKNOWN_REASONS` ([src/learnloop/teacher/lesson_reply_report.py](../../../../../../src/learnloop/teacher/lesson_reply_report.py), line 121)
- `_REVEAL_BRANCHES` ([src/learnloop/teacher/lesson_reply_report.py](../../../../../../src/learnloop/teacher/lesson_reply_report.py), line 123)
- `_SCREEN_WRITERS` ([src/learnloop/teacher/lesson_reply_report.py](../../../../../../src/learnloop/teacher/lesson_reply_report.py), line 124)
- `_EXPOSURE_WRITERS` ([src/learnloop/teacher/lesson_reply_report.py](../../../../../../src/learnloop/teacher/lesson_reply_report.py), line 125)
- `LIMITS` ([src/learnloop/teacher/lesson_reply_report.py](../../../../../../src/learnloop/teacher/lesson_reply_report.py), line 738)
- `_UNKNOWN_WORDS` ([src/learnloop/teacher/lesson_reply_report.py](../../../../../../src/learnloop/teacher/lesson_reply_report.py), line 747)

### Explicit exports

`__all__` declares:

- `ATTEMPT_CLASSES`
- `CHECK_CLASSES`
- `ENDS_CTE`
- `EVIDENCE_CLASSES`
- `End`
- `GENERATED_ENDS`
- `LIMITS`
- `Openings`
- `Rows`
- `Turns`
- `UNKNOWN_REASONS`
- `attempt_class`
- `before_any_attempt`
- `branch_without_unopened`
- `classify`
- `cold_lane_class`
- `exposure_class`
- `live_door`
- `publication_class`
- `report`
- `screen_class`
- `standing`

## Internal implementation anchors

- `_first_reason(reasons: Iterable[str]) -> str` ([source](../../../../../../src/learnloop/teacher/lesson_reply_report.py), line 247)
- `_displays_unopened(turns: list[tuple[int, bool, str]], opening: LR.Opening, at: Any) -> str | None` ([source](../../../../../../src/learnloop/teacher/lesson_reply_report.py), line 350) — ``unopened`` when every display among ``turns`` was saved after the lesson was last opened as of ``at``, ``opened`` when one was not, ``None`` when there is no display, ``not_judged`` when nothing can be said.
- `_second(stamp: Any) -> str | None` ([source](../../../../../../src/learnloop/teacher/lesson_reply_report.py), line 428)
- `_loads(text: Any) -> dict[str, Any]` ([source](../../../../../../src/learnloop/teacher/lesson_reply_report.py), line 465)
- `_chunks(values: Iterable[str]) -> Iterable[list[str]]` ([source](../../../../../../src/learnloop/teacher/lesson_reply_report.py), line 473)
- `_by_ids(connection: Any, sql: str, ids: Iterable[str], cost: Counter) -> list[Any]` ([source](../../../../../../src/learnloop/teacher/lesson_reply_report.py), line 480)
- `_attempts(connection: Any, exposed_at_answer: set[str], cost: Counter) -> dict[str, dict[str, Any]]` ([source](../../../../../../src/learnloop/teacher/lesson_reply_report.py), line 489)
- `_ends(connection: Any, cost: Counter) -> tuple[list[End], Counter, list[Mapping[str, Any]]]` ([source](../../../../../../src/learnloop/teacher/lesson_reply_report.py), line 512) — Every ended check as its writer stored it, the answers' own ends per month, and the certification records.
- `_cold_retries(connection: Any, cost: Counter) -> list[End]` ([source](../../../../../../src/learnloop/teacher/lesson_reply_report.py), line 555)
- `_certifications(connection: Any, records: list[Mapping[str, Any]], cost: Counter) -> list[End]` ([source](../../../../../../src/learnloop/teacher/lesson_reply_report.py), line 582)
- `_first_attempt(connection: Any, end: End, cost: Counter) -> str | None` ([source](../../../../../../src/learnloop/teacher/lesson_reply_report.py), line 604)
- `_named(end: End) -> tuple[set[str], set[str]]` ([source](../../../../../../src/learnloop/teacher/lesson_reply_report.py), line 615) — The reveal ids and other lessons' check ids an end's attribution reads.
- `_rows(connection: Any, reveal_ids: set[str], check_ids: set[str], cost: Counter) -> Rows` ([source](../../../../../../src/learnloop/teacher/lesson_reply_report.py), line 627)
- `_openings(connection: Any, lessons: set[str], cost: Counter) -> Openings` ([source](../../../../../../src/learnloop/teacher/lesson_reply_report.py), line 639)
- `_turns(connection: Any, lessons: set[str], cost: Counter) -> dict[str, Turns]` ([source](../../../../../../src/learnloop/teacher/lesson_reply_report.py), line 650)
- `_lessons_named(rows: Rows) -> set[str]` ([source](../../../../../../src/learnloop/teacher/lesson_reply_report.py), line 663)
- `_check_months(connection: Any, cost: Counter) -> dict[str, dict[str, Any]]` ([source](../../../../../../src/learnloop/teacher/lesson_reply_report.py), line 697)
- `_attempt_words(month: str, entry: Mapping[str, Any]) -> str` ([source](../../../../../../src/learnloop/teacher/lesson_reply_report.py), line 753)
- `_check_words(entry: Mapping[str, Any]) -> str` ([source](../../../../../../src/learnloop/teacher/lesson_reply_report.py), line 763)

## Who imports or calls it

> [!note] Static evidence boundary
> “Calls” below means a direct call through a statically imported name that the AST can resolve. Registry, entry-point, reflection, and string-based dispatch can add runtime consumers.

- [[Reference/Modules/learnloop/teacher/report|learnloop.teacher.report]] — imports `module`; statically calls `report`

## Dependencies

### LearnLoop dependencies

- [[Reference/Modules/learnloop/attempts/check_end_records|learnloop.attempts.check_end_records]] — imports `module`
- [[Reference/Modules/learnloop/attempts/lesson_priming|learnloop.attempts.lesson_priming]] — imports `module`; calls `lessons_in`, `unopened_rows`
- [[Reference/Modules/learnloop/db/lesson_replies|learnloop.db.lesson_replies]] — imports `module`; calls `Opening`, `instant`, `is_display`, `lesson_of`, `opened_through`, `opening`
- [[Reference/Modules/learnloop/diagnosis/remediation|learnloop.diagnosis.remediation]] — imports `WITHDRAWN_COLD_RETRY_OUTCOME`
- [[Reference/Modules/learnloop/provenance|learnloop.provenance]] — imports `MAX_ALTERNATIVES`
- [[Reference/Modules/learnloop/serve_eligibility|learnloop.serve_eligibility]] — imports `module`; calls `EligibilityInputs`, `answer_shown`, `submit_exposure`

### Platform and third-party dependencies

- Standard library: `__future__`, `collections`, `dataclasses`, `json`, `typing`
- Third party: none imported directly

## Larger workflow participation

Use this module in context through:

- [[Initialize a Vault]]
- [[Start a Learning Cycle]]

Static participation evidence comes from [[Reference/Modules/learnloop/teacher/report|learnloop.teacher.report]].

The workflow notes own end-to-end sequencing; this reference owns only the module-level source map, contracts, and change surface.

## Tests that define behavior

- [tests/test_lesson_reply_report.py](../../../../../../tests/test_lesson_reply_report.py) — direct import
  - `test_a_certification_withdrawal_with_a_record_is_classified_and_its_stated_exclusion_is_said`
  - `test_a_check_and_its_later_primed_answer_appear_in_both_lists_and_the_words_say_not_to_add_them`
  - `test_a_cold_retry_withdrawn_on_an_opened_reply_or_another_row_is_not_by_such_a_reply`
  - `test_a_cold_retry_withdrawn_on_unopened_replies_before_any_attempt_is_counted_once_and_one_attempted_first_is_not`
  - `test_a_generated_check_withdrawn_because_its_lesson_went_on_while_unopened_is_counted_and_one_open_is_not`
  - `test_a_withdrawal_naming_a_verdict_stand_in_is_unknown`
  - `test_an_attempt_in_the_same_second_as_the_end_makes_it_unknown`
  - `test_an_attempt_recorded_decided_is_counted_once_however_many_lessons_and_rows`
  - `test_an_end_without_a_record_cannot_be_attributed_and_matches_the_stage_records_count`
  - `test_opened_through_for_many_instants_is_the_definitions_answer`
  - `test_re_teaching_by_another_lessons_unopened_check_is_attributed_from_its_check_ids`
  - `test_recorded_evidence_classes_are_each_shown_and_unknown_ends_say_why`
  - `test_recorded_exposure_ends_are_classified_alone_not_alone_and_unknown_from_their_records`
  - `test_recorded_not_decided_help_unknown_before_the_record_and_other_writers_are_each_shown_with_their_count`
  - `test_screen_refusals_are_classified_same_different_and_unknown_from_their_records`
  - `test_statements_and_folded_rows_grow_linearly_with_events`
  - `test_the_live_door_filter_names_codes_their_writers_actually_write`
  - `test_the_stage_records_sql_opens_with_the_reports_shared_reads`
  - `test_the_words_state_the_proxys_limits_and_the_teacher_report_carries_them`

## Modification guidance

- Make changes here when the responsibility remains lesson reply report within learnloop.teacher; otherwise move the behavior to its owning boundary.
- Run the directly importing tests below, then the architecture/import-linter checks when imports or public ownership change.
- Treat `__all__` as an intentional compatibility surface and update consumers and documentation when it changes.

### Regeneration and review checklist

1. Modify [src/learnloop/teacher/lesson_reply_report.py](../../../../../../src/learnloop/teacher/lesson_reply_report.py) and its owning tests.
2. Regenerate [[Module Catalog]] so imports, symbols, source provenance, and test anchors remain current.
3. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_validate.py`.
4. If ownership or workflow behavior changed, update the linked canonical concept or workflow note—not a duplicate explanation here.
