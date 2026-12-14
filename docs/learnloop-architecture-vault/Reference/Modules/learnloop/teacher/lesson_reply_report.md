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
| Source lines | 990 |
| Owning package | [[Reference/Modules/learnloop/teacher/_package|learnloop.teacher]] |
| Architecture layer | `domain` |
| Refactor status | `ACTIVE` |

## Public API

- `class Openings` ([source](../../../../../../src/learnloop/teacher/lesson_reply_report.py), line 145) — Each lesson's :class:`LR.Opening` at any instant, from its foreground intervals read once.
  - `__init__(self, judged: Mapping[str, bool], intervals: Mapping[str, Iterable[tuple[Any, Any]]], cost: Counter | None=None) -> None` (line 155; internal)
  - `judged(self, lesson: str) -> bool` (line 177; public)
  - `at(self, lesson: str, instant: Any) -> LR.Opening` (line 180; public)
  - `for_rows(self, rows: Iterable[Any], instant: Any) -> dict[str, LR.Opening]` (line 201; public)
- `live_door(origin: Any, attempt_type: Any, surface: Any) -> bool` ([source](../../../../../../src/learnloop/teacher/lesson_reply_report.py), line 210) — Whether an attempt was written by a door a learner answers through (see the codes above).
- `help_taken(hints_used: Any, attempt_type: Any, worked_help: bool) -> bool` ([source](../../../../../../src/learnloop/teacher/lesson_reply_report.py), line 216) — Whether the learner took help on the attempt, as submit's own decision reads it: a priming the learner chose is never a lesson's, whatever the door recorded beside it.
- `attempt_class(payload: Mapping[str, Any] | None, *, helped: bool) -> tuple[str, tuple[str, ...]]` ([source](../../../../../../src/learnloop/teacher/lesson_reply_report.py), line 223) — One primed live attempt's class and, when decided, the lessons named (pure).
- `class Rows` ([source](../../../../../../src/learnloop/teacher/lesson_reply_report.py), line 254) — The rows and checks the records name, read by id: ledger rows, verdict stand-ins (``(display kind, basis)``), other lessons' checks (``(lesson, created_at)``).
- `branch_without_unopened(name: str, ids: Sequence[str], overflow: int, rows: Rows, openings: Openings, at: Any) -> tuple[str, frozenset[str]]` ([source](../../../../../../src/learnloop/teacher/lesson_reply_report.py), line 271) — Whether a branch of the delayed checks' exposure rule that held still holds without the lesson rows (or, for re-teaching, other lessons' checks) not opened as of ``at``: ``holds``, ``gone`` (with the ids removed), or the reason it cannot be said.
- `exposure_class(facts: Mapping[str, Any], rows: Rows, openings: Openings) -> str` ([source](../../../../../../src/learnloop/teacher/lesson_reply_report.py), line 325) — An end the worker, a door or the serving build recorded (pure): the deciding branch without the unopened rows, then whether it decided alone, from the record's ``decided_alone``.
- `class Span` ([source](../../../../../../src/learnloop/teacher/lesson_reply_report.py), line 366) — What a range of a lesson's turns holds: how many displays and other turns, and the displays' earliest and latest stamps (``None`` when a display's stamp cannot be read).
- `class Turns` ([source](../../../../../../src/learnloop/teacher/lesson_reply_report.py), line 377) — A lesson's turns read once, sorted by seq, so that what any range of them holds is a search, not a scan.
  - `__init__(self, rows: Iterable[tuple[int, bool, str]]=(), cost: Counter | None=None) -> None` (line 386; internal)
  - `_pick(a: Any, b: Any, choose: Any) -> Any` (line 409; internal)
  - `span(self, after: Any, through: Any, cost: Counter | None=None) -> Span` (line 414; public) — The turns with ``after < seq <= through`` (an open side when not a number).
- `publication_class(facts: Mapping[str, Any], turns: Turns, opening: LR.Opening, at: Any, cost: Counter | None=None) -> str` ([source](../../../../../../src/learnloop/teacher/lesson_reply_report.py), line 454) — A claimed check never published because its lesson's journal moved (pure).
- `screen_class(facts: Mapping[str, Any], turns: Turns, opening: LR.Opening, at: Any, cost: Counter | None=None) -> str` ([source](../../../../../../src/learnloop/teacher/lesson_reply_report.py), line 477) — A question its screen refused (pure).
- `standing(item: str, at: str, rows: Sequence[SE.RevealRow]) -> bool` ([source](../../../../../../src/learnloop/teacher/lesson_reply_report.py), line 494) — The cold lane's withdrawal for an answer shown: submit's exposure primes the item and no lapse of time clears it.
- `cold_lane_class(item: str | None, at: Any, ids: Sequence[str], overflow: int, rows: Rows, openings: Openings) -> str` ([source](../../../../../../src/learnloop/teacher/lesson_reply_report.py), line 502) — A repair cold retry or a certification probe withdrawn because its answer was shown (pure): the decision's rows again, as submit's exposure reads them at the decision's instant, without the lesson rows not opened then.
- `answer_lookup_sql() -> str` ([source](../../../../../../src/learnloop/teacher/lesson_reply_report.py), line 535) — The first attempt on an item that happened in ``[from, before)``.
- `answered_between(first: Any, start: Any, end: Any) -> str | None` ([source](../../../../../../src/learnloop/teacher/lesson_reply_report.py), line 551) — Whether the check's item was answered while the check stood, from its start to its end's own write (pure): ``answered_first`` when an answer came in a whole second strictly between them; ``same_second`` (unknown) when the only answers share the start's or the end's second, since…
- `class End` ([source](../../../../../../src/learnloop/teacher/lesson_reply_report.py), line 585) — One ended check, before attribution.
- `classify(end: End, *, answered: str | None, rows: Rows, openings: Openings, turns: Mapping[str, Turns], cost: Counter | None=None) -> str` ([source](../../../../../../src/learnloop/teacher/lesson_reply_report.py), line 835) — An end's class (pure): what its own row decides; then "before any answer" (``answered``, from :func:`answered_between`); then its record, asked at the decision's instant.
- `report(repository: Any, *, cost: Counter | None=None) -> dict[str, Any]` ([source](../../../../../../src/learnloop/teacher/lesson_reply_report.py), line 958) — Both counters per month, and their lines.

### Module constants

- `ENDS_CTE` ([src/learnloop/teacher/lesson_reply_report.py](../../../../../../src/learnloop/teacher/lesson_reply_report.py), line 60)
- `GENERATED_ENDS` ([src/learnloop/teacher/lesson_reply_report.py](../../../../../../src/learnloop/teacher/lesson_reply_report.py), line 76)
- `EVIDENCE_CLASSES` ([src/learnloop/teacher/lesson_reply_report.py](../../../../../../src/learnloop/teacher/lesson_reply_report.py), line 80)
- `LIVE_ORIGIN` ([src/learnloop/teacher/lesson_reply_report.py](../../../../../../src/learnloop/teacher/lesson_reply_report.py), line 89)
- `NOT_LIVE_ATTEMPT_TYPES` ([src/learnloop/teacher/lesson_reply_report.py](../../../../../../src/learnloop/teacher/lesson_reply_report.py), line 90)
- `NOT_LIVE_SURFACES` ([src/learnloop/teacher/lesson_reply_report.py](../../../../../../src/learnloop/teacher/lesson_reply_report.py), line 91)
- `HINTED_ATTEMPT` ([src/learnloop/teacher/lesson_reply_report.py](../../../../../../src/learnloop/teacher/lesson_reply_report.py), line 94)
- `ATTEMPT_CLASSES` ([src/learnloop/teacher/lesson_reply_report.py](../../../../../../src/learnloop/teacher/lesson_reply_report.py), line 96)
- `BY_REPLY` ([src/learnloop/teacher/lesson_reply_report.py](../../../../../../src/learnloop/teacher/lesson_reply_report.py), line 99)
- `BY_REPLY_SAME` ([src/learnloop/teacher/lesson_reply_report.py](../../../../../../src/learnloop/teacher/lesson_reply_report.py), line 102)
- `BY_REPLY_JOINTLY` ([src/learnloop/teacher/lesson_reply_report.py](../../../../../../src/learnloop/teacher/lesson_reply_report.py), line 105)
- `BY_REPLY_NOT_ALONE` ([src/learnloop/teacher/lesson_reply_report.py](../../../../../../src/learnloop/teacher/lesson_reply_report.py), line 107)
- `BY_REPLY_ALONE_UNKNOWN` ([src/learnloop/teacher/lesson_reply_report.py](../../../../../../src/learnloop/teacher/lesson_reply_report.py), line 108)
- `NOT_BY_REPLY` ([src/learnloop/teacher/lesson_reply_report.py](../../../../../../src/learnloop/teacher/lesson_reply_report.py), line 109)
- `JOURNAL_ADVANCED` ([src/learnloop/teacher/lesson_reply_report.py](../../../../../../src/learnloop/teacher/lesson_reply_report.py), line 111)
- `SCREEN_SAME_UNOPENED` ([src/learnloop/teacher/lesson_reply_report.py](../../../../../../src/learnloop/teacher/lesson_reply_report.py), line 112)
- `SCREEN_SAME_OPENED` ([src/learnloop/teacher/lesson_reply_report.py](../../../../../../src/learnloop/teacher/lesson_reply_report.py), line 113)
- `SCREEN_SAME_UNKNOWN` ([src/learnloop/teacher/lesson_reply_report.py](../../../../../../src/learnloop/teacher/lesson_reply_report.py), line 114)
- `SCREEN_DIFFERENT` ([src/learnloop/teacher/lesson_reply_report.py](../../../../../../src/learnloop/teacher/lesson_reply_report.py), line 115)
- `SCREEN_UNKNOWN` ([src/learnloop/teacher/lesson_reply_report.py](../../../../../../src/learnloop/teacher/lesson_reply_report.py), line 116)
- `UNKNOWN` ([src/learnloop/teacher/lesson_reply_report.py](../../../../../../src/learnloop/teacher/lesson_reply_report.py), line 117)
- `NO_RECORD` ([src/learnloop/teacher/lesson_reply_report.py](../../../../../../src/learnloop/teacher/lesson_reply_report.py), line 118)
- `ANSWERED_FIRST` ([src/learnloop/teacher/lesson_reply_report.py](../../../../../../src/learnloop/teacher/lesson_reply_report.py), line 119)
- `SAME_SECOND` ([src/learnloop/teacher/lesson_reply_report.py](../../../../../../src/learnloop/teacher/lesson_reply_report.py), line 120)
- `AT_ANSWER` ([src/learnloop/teacher/lesson_reply_report.py](../../../../../../src/learnloop/teacher/lesson_reply_report.py), line 121)
- `CHECK_CLASSES` ([src/learnloop/teacher/lesson_reply_report.py](../../../../../../src/learnloop/teacher/lesson_reply_report.py), line 122)
- `NOT_JUDGED` ([src/learnloop/teacher/lesson_reply_report.py](../../../../../../src/learnloop/teacher/lesson_reply_report.py), line 127)
- `STAND_IN` ([src/learnloop/teacher/lesson_reply_report.py](../../../../../../src/learnloop/teacher/lesson_reply_report.py), line 128)
- `IDS_OVERFLOWED` ([src/learnloop/teacher/lesson_reply_report.py](../../../../../../src/learnloop/teacher/lesson_reply_report.py), line 129)
- `UNREADABLE` ([src/learnloop/teacher/lesson_reply_report.py](../../../../../../src/learnloop/teacher/lesson_reply_report.py), line 130)
- `NOT_REPRODUCED` ([src/learnloop/teacher/lesson_reply_report.py](../../../../../../src/learnloop/teacher/lesson_reply_report.py), line 131)
- `UNKNOWN_REASONS` ([src/learnloop/teacher/lesson_reply_report.py](../../../../../../src/learnloop/teacher/lesson_reply_report.py), line 133)
- `_REVEAL_BRANCHES` ([src/learnloop/teacher/lesson_reply_report.py](../../../../../../src/learnloop/teacher/lesson_reply_report.py), line 135)
- `_SCREEN_WRITERS` ([src/learnloop/teacher/lesson_reply_report.py](../../../../../../src/learnloop/teacher/lesson_reply_report.py), line 136)
- `_EXPOSURE_WRITERS` ([src/learnloop/teacher/lesson_reply_report.py](../../../../../../src/learnloop/teacher/lesson_reply_report.py), line 137)
- `LIMITS` ([src/learnloop/teacher/lesson_reply_report.py](../../../../../../src/learnloop/teacher/lesson_reply_report.py), line 905)
- `_UNKNOWN_WORDS` ([src/learnloop/teacher/lesson_reply_report.py](../../../../../../src/learnloop/teacher/lesson_reply_report.py), line 917)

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
- `Span`
- `Turns`
- `UNKNOWN_REASONS`
- `answer_lookup_sql`
- `answered_between`
- `attempt_class`
- `branch_without_unopened`
- `classify`
- `cold_lane_class`
- `exposure_class`
- `help_taken`
- `live_door`
- `publication_class`
- `report`
- `screen_class`
- `standing`

## Internal implementation anchors

- `_first_reason(reasons: Iterable[str]) -> str` ([source](../../../../../../src/learnloop/teacher/lesson_reply_report.py), line 266)
- `_displays_unopened(span: Span, opening: LR.Opening, at: Any) -> str | None` ([source](../../../../../../src/learnloop/teacher/lesson_reply_report.py), line 440) — ``unopened`` when every display in ``span`` was saved after the lesson was last opened as of ``at``, ``opened`` when one was not (or its stamp cannot be read, which is never called unopened), ``None`` when there is no display, ``not_judged`` when nothing can be said.
- `_second(stamp: Any) -> str | None` ([source](../../../../../../src/learnloop/teacher/lesson_reply_report.py), line 524)
- `_next_second(second: str) -> str` ([source](../../../../../../src/learnloop/teacher/lesson_reply_report.py), line 529)
- `_loads(text: Any) -> dict[str, Any]` ([source](../../../../../../src/learnloop/teacher/lesson_reply_report.py), line 602)
- `_chunks(values: Iterable[str]) -> Iterable[list[str]]` ([source](../../../../../../src/learnloop/teacher/lesson_reply_report.py), line 610)
- `_by_ids(connection: Any, sql: str, ids: Iterable[str], cost: Counter) -> list[Any]` ([source](../../../../../../src/learnloop/teacher/lesson_reply_report.py), line 617)
- `_payload(text: Any) -> dict[str, Any] | None` ([source](../../../../../../src/learnloop/teacher/lesson_reply_report.py), line 626) — An attempt's debug payload, or None when it is missing or cannot be read (nothing can be said of it).
- `_worked_help(connection: Any, cost: Counter) -> set[str]` ([source](../../../../../../src/learnloop/teacher/lesson_reply_report.py), line 638)
- `_attempts(connection: Any, cost: Counter) -> dict[str, dict[str, Any]]` ([source](../../../../../../src/learnloop/teacher/lesson_reply_report.py), line 649)
- `_ends(connection: Any, cost: Counter) -> tuple[list[End], Counter, list[Mapping[str, Any]]]` ([source](../../../../../../src/learnloop/teacher/lesson_reply_report.py), line 673) — Every ended check as its writer stored it, the answers' own ends per month, and the certification records.
- `_cold_retries(connection: Any, cost: Counter) -> list[End]` ([source](../../../../../../src/learnloop/teacher/lesson_reply_report.py), line 716)
- `_certifications(connection: Any, records: list[Mapping[str, Any]], cost: Counter) -> list[End]` ([source](../../../../../../src/learnloop/teacher/lesson_reply_report.py), line 744)
- `_answered(connection: Any, end: End, cost: Counter) -> str | None` ([source](../../../../../../src/learnloop/teacher/lesson_reply_report.py), line 770)
- `_named(end: End) -> tuple[set[str], set[str]]` ([source](../../../../../../src/learnloop/teacher/lesson_reply_report.py), line 782) — The reveal ids and other lessons' check ids an end's attribution reads.
- `_rows(connection: Any, reveal_ids: set[str], check_ids: set[str], cost: Counter) -> Rows` ([source](../../../../../../src/learnloop/teacher/lesson_reply_report.py), line 794)
- `_openings(connection: Any, lessons: set[str], cost: Counter) -> Openings` ([source](../../../../../../src/learnloop/teacher/lesson_reply_report.py), line 806)
- `_turns(connection: Any, lessons: set[str], cost: Counter) -> dict[str, Turns]` ([source](../../../../../../src/learnloop/teacher/lesson_reply_report.py), line 817)
- `_lessons_named(rows: Rows) -> set[str]` ([source](../../../../../../src/learnloop/teacher/lesson_reply_report.py), line 830)
- `_check_months(connection: Any, cost: Counter) -> dict[str, dict[str, Any]]` ([source](../../../../../../src/learnloop/teacher/lesson_reply_report.py), line 864)
- `_attempt_words(month: str, entry: Mapping[str, Any]) -> str` ([source](../../../../../../src/learnloop/teacher/lesson_reply_report.py), line 923)
- `_check_words(entry: Mapping[str, Any]) -> str` ([source](../../../../../../src/learnloop/teacher/lesson_reply_report.py), line 934)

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
- [[Reference/Modules/learnloop/hints/kinds|learnloop.hints.kinds]] — imports `WORKED_LEVELS`
- [[Reference/Modules/learnloop/provenance|learnloop.provenance]] — imports `MAX_ALTERNATIVES`
- [[Reference/Modules/learnloop/serve_eligibility|learnloop.serve_eligibility]] — imports `module`; calls `EligibilityInputs`, `answer_shown`, `submit_exposure`

### Platform and third-party dependencies

- Standard library: `__future__`, `bisect`, `collections`, `dataclasses`, `datetime`, `json`, `typing`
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
  - `test_a_later_branch_whose_read_failed_leaves_whether_it_was_alone_unknown`
  - `test_a_missing_decision_instant_is_unknown_never_another_stamp`
  - `test_a_turn_range_is_answered_from_its_extremes_exactly`
  - `test_a_withdrawal_naming_a_verdict_stand_in_is_unknown`
  - `test_an_answer_between_the_decision_and_the_ends_write_was_answered_first`
  - `test_an_answer_in_the_checks_start_second_or_its_ends_second_is_unknown_fraction_or_not`
  - `test_an_answer_that_happened_while_the_check_stood_counts_however_late_it_was_imported`
  - `test_an_attempt_in_the_same_second_as_the_end_makes_it_unknown`
  - `test_an_attempt_recorded_decided_is_counted_once_however_many_lessons_and_rows`
  - `test_an_end_without_a_record_cannot_be_attributed_and_matches_the_check_end_query`
  - `test_different_unopened_replies_behind_each_branch_account_for_it_jointly_not_as_the_same_ones`
  - `test_opened_through_for_many_instants_is_the_definitions_answer`
  - `test_re_teaching_by_another_lessons_unopened_check_is_attributed_from_its_check_ids`
  - `test_recorded_evidence_classes_are_each_shown_and_unknown_ends_say_why`
  - `test_recorded_exposure_ends_are_classified_alone_not_alone_and_unknown_from_their_records`
  - `test_recorded_not_decided_help_unknown_before_the_record_and_other_writers_are_each_shown_with_their_count`
  - `test_screen_refusals_are_classified_same_different_and_unknown_from_their_records`
  - `test_the_answer_lookup_is_an_index_range_on_the_item_and_its_stamps`
  - `test_the_check_end_queries_open_with_the_reports_shared_reads`
  - `test_the_live_door_filter_names_codes_their_writers_actually_write`
  - `test_the_reports_work_grows_with_ends_answers_and_turns_never_with_their_products`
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
