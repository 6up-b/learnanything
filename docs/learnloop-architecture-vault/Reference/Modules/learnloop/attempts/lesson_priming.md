---
title: "learnloop.attempts.lesson_priming"
type: "module-reference"
status: "current"
refactor_status: "ACTIVE"
version: "1.0.0"
source_path: "src/learnloop/attempts/lesson_priming.py"
source_paths:
  - "src/learnloop/attempts/lesson_priming.py"
generated: true
generated_at: "2026-11-02"
package: "learnloop.attempts"
layer: "domain"
concepts:
  - "Learning System"
workflows:
  - "Process Model Output"
  - "Inspect Persistent State"
aliases:
  - "learnloop.attempts.lesson_priming module"
  - "src/learnloop/attempts/lesson_priming.py"
tags:
  - "docs/module"
  - "architecture/reference"
  - "refactor/active"
  - "layer/domain"
  - "package/learnloop-attempts"
---

# `learnloop.attempts.lesson_priming`

> [!info] Generated source reference
> Facts in this note are generated from the Python AST and repository tests, at the commit in [[Reference/_generated|Generated Reference Provenance]]. Purpose and change guidance are conservative inferences from those facts. Regenerate with `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_generate.py`; do not hand-edit generated sections.

Up: [[Reference/Modules/learnloop/attempts/_package|learnloop.attempts]] · Root: [[Module Catalog]] · Jump to [[#Public API|API]], [[#Who imports or calls it|callers]], [[#Tests that define behavior|tests]], or [[#Modification guidance|change guidance]].

## Why this module exists

`learnloop.attempts.lesson_priming` exists within [[Reference/Modules/learnloop/attempts/_package|learnloop.attempts]] to own the behavior summarized by its module contract: Whether lesson replies the learner had not opened decided an answer's priming: recorded when it happens.

The authoritative system-level explanation remains in [[Learning System]]; this note records where this source module participates rather than restating those concepts.

^module-purpose

## Source facts

| Fact | Value |
|---|---|
| Source | [src/learnloop/attempts/lesson_priming.py](../../../../../../src/learnloop/attempts/lesson_priming.py) |
| Source lines | 304 |
| Owning package | [[Reference/Modules/learnloop/attempts/_package|learnloop.attempts]] |
| Architecture layer | `domain` |
| Refactor status | `ACTIVE` |

## Public API

- `class PrimingFact` ([source](../../../../../../src/learnloop/attempts/lesson_priming.py), line 55) — What a route's priming owed to lesson replies the learner had not opened.
  - `payload(self) -> dict[str, Any]` (line 61; public)
  - `from_payload(cls, value: Any) -> PrimingFact | None` (line 65; public)
- `primed(inputs: serve_eligibility.EligibilityInputs) -> bool` ([source](../../../../../../src/learnloop/attempts/lesson_priming.py), line 85)
- `without(inputs: serve_eligibility.EligibilityInputs, ids: Iterable[str]) -> serve_eligibility.EligibilityInputs` ([source](../../../../../../src/learnloop/attempts/lesson_priming.py), line 89) — The same inputs without the rows named.
- `decided_by(inputs: serve_eligibility.EligibilityInputs, unopened_ids: Iterable[str]) -> bool` ([source](../../../../../../src/learnloop/attempts/lesson_priming.py), line 97) — Primed on ``inputs``, and not primed on the same inputs without the rows in ``unopened_ids``.
- `sufficient(rows: Iterable[Any], unopened_ids: Iterable[str]) -> bool` ([source](../../../../../../src/learnloop/attempts/lesson_priming.py), line 104) — The rows named in ``unopened_ids`` alone reach the priming threshold.
- `class Unopened` ([source](../../../../../../src/learnloop/attempts/lesson_priming.py), line 113) — The lesson rows among some counted rows that were not opened as of an instant.
- `unopened_rows(rows: Iterable[Any], openings: Mapping[str, LR.Opening], at: Any) -> Unopened` ([source](../../../../../../src/learnloop/attempts/lesson_priming.py), line 122) — Which of ``rows`` (ledger rows or verdict stand-ins) are a lesson's display not opened as of ``at``.
- `lessons_in(rows: Iterable[Any]) -> set[str]` ([source](../../../../../../src/learnloop/attempts/lesson_priming.py), line 142)
- `door_fact(inputs: serve_eligibility.EligibilityInputs, exposure: serve_eligibility.SubmitExposure, openings: Mapping[str, LR.Opening]) -> PrimingFact` ([source](../../../../../../src/learnloop/attempts/lesson_priming.py), line 146) — The fact for a priming submit's rule decided on ``inputs`` (whose reading is ``exposure``).
- `read_openings(repository: Any, lesson_ids: Iterable[str], at: Any) -> dict[str, LR.Opening]` ([source](../../../../../../src/learnloop/attempts/lesson_priming.py), line 162)
- `at_door(repository: Any, inputs: serve_eligibility.EligibilityInputs, exposure: serve_eligibility.SubmitExposure) -> PrimingFact` ([source](../../../../../../src/learnloop/attempts/lesson_priming.py), line 170) — :func:`door_fact` with the openings read now.
- `refusal_decided(repository: Any, inputs: serve_eligibility.EligibilityInputs) -> bool` ([source](../../../../../../src/learnloop/attempts/lesson_priming.py), line 181) — Whether a refusal decided on ``inputs`` was decided by unopened lesson replies (its words name that cause).
- `sufficient_alone(repository: Any, inputs: serve_eligibility.EligibilityInputs, *, strict: bool=False) -> tuple[str, ...]` ([source](../../../../../../src/learnloop/attempts/lesson_priming.py), line 194) — For a screen shown before the answer: the lessons whose replies, not opened as of ``inputs.at``, are enough on their own to make an answer on the item count as practice (their rows in submit's window, summed); empty when they are not.
- `class LessonReplyRecord` ([source](../../../../../../src/learnloop/attempts/lesson_priming.py), line 221) — What decided an answer's priming, carried on its draft from the decision to the debug payload.
- `door_record(repository: Any, inputs: serve_eligibility.EligibilityInputs, exposure: serve_eligibility.SubmitExposure, *, at: str) -> LessonReplyRecord` ([source](../../../../../../src/learnloop/attempts/lesson_priming.py), line 235) — The record where submit's rule primed the draft, taken at the decision: the counted rows and the openings move on after this instant.
- `with_delayed(record: LessonReplyRecord | None, fact: PrimingFact) -> LessonReplyRecord` ([source](../../../../../../src/learnloop/attempts/lesson_priming.py), line 244) — ``record`` with the delayed route's fact added (a draft the door did not prime has no record yet).
- `payload_facts(draft: Any) -> dict[str, Any]` ([source](../../../../../../src/learnloop/attempts/lesson_priming.py), line 250) — The attempt's debug payload keys for what primed it (none where nothing was recorded, so every other payload is unchanged).
- `replayed_facts(payload: Mapping[str, Any]) -> dict[str, Any]` ([source](../../../../../../src/learnloop/attempts/lesson_priming.py), line 269) — The replay draft's priming record: the recorded keys, present ones only, their values kept as JSON text so that a field a later writer adds survives and nothing is synthesized (never re-derived: the window and the openings have moved on by then).
- `recorded_lesson_reply_primed(payload: Mapping[str, Any]) -> bool` ([source](../../../../../../src/learnloop/attempts/lesson_priming.py), line 278) — Whether the attempt's recorded facts say lesson replies not opened decided its priming: every route recorded says ``decided`` (an answer primed by both routes needs both), and at least one was recorded.
- `evaluate_quietly(read: Callable[[], PrimingFact], *, what: str) -> PrimingFact` ([source](../../../../../../src/learnloop/attempts/lesson_priming.py), line 287) — ``read()``, or ``unknown`` when it fails (logged): a fact about a decision never fails the answer.

### Module constants

- `LOG` ([src/learnloop/attempts/lesson_priming.py](../../../../../../src/learnloop/attempts/lesson_priming.py), line 40)
- `DECIDED` ([src/learnloop/attempts/lesson_priming.py](../../../../../../src/learnloop/attempts/lesson_priming.py), line 42)
- `NOT_DECIDED` ([src/learnloop/attempts/lesson_priming.py](../../../../../../src/learnloop/attempts/lesson_priming.py), line 43)
- `UNKNOWN` ([src/learnloop/attempts/lesson_priming.py](../../../../../../src/learnloop/attempts/lesson_priming.py), line 44)
- `OUTCOMES` ([src/learnloop/attempts/lesson_priming.py](../../../../../../src/learnloop/attempts/lesson_priming.py), line 45)
- `COUNTED_IDS_KEY` ([src/learnloop/attempts/lesson_priming.py](../../../../../../src/learnloop/attempts/lesson_priming.py), line 48)
- `DOOR_KEY` ([src/learnloop/attempts/lesson_priming.py](../../../../../../src/learnloop/attempts/lesson_priming.py), line 49)
- `READ_AT_KEY` ([src/learnloop/attempts/lesson_priming.py](../../../../../../src/learnloop/attempts/lesson_priming.py), line 50)
- `DELAYED_KEY` ([src/learnloop/attempts/lesson_priming.py](../../../../../../src/learnloop/attempts/lesson_priming.py), line 51)
- `UNKNOWN_FACT` ([src/learnloop/attempts/lesson_priming.py](../../../../../../src/learnloop/attempts/lesson_priming.py), line 71)
- `PAYLOAD_KEYS` ([src/learnloop/attempts/lesson_priming.py](../../../../../../src/learnloop/attempts/lesson_priming.py), line 217)

### Explicit exports

`__all__` declares:

- `COUNTED_IDS_KEY`
- `DECIDED`
- `DELAYED_KEY`
- `DOOR_KEY`
- `LessonReplyRecord`
- `NOT_DECIDED`
- `OUTCOMES`
- `PAYLOAD_KEYS`
- `PrimingFact`
- `READ_AT_KEY`
- `UNKNOWN`
- `UNKNOWN_FACT`
- `Unopened`
- `at_door`
- `decided_by`
- `door_fact`
- `door_record`
- `evaluate_quietly`
- `lessons_in`
- `payload_facts`
- `primed`
- `read_openings`
- `recorded_lesson_reply_primed`
- `refusal_decided`
- `replayed_facts`
- `sufficient`
- `sufficient_alone`
- `unopened_rows`
- `with_delayed`
- `without`

## Internal implementation anchors

- `_row_id(row: Any) -> str` ([source](../../../../../../src/learnloop/attempts/lesson_priming.py), line 77)
- `_row_field(row: Any, name: str) -> Any` ([source](../../../../../../src/learnloop/attempts/lesson_priming.py), line 81)

## Who imports or calls it

> [!note] Static evidence boundary
> “Calls” below means a direct call through a statically imported name that the AST can resolve. Registry, entry-point, reflection, and string-based dispatch can add runtime consumers.

- [[Reference/Modules/learnloop/attempts/attempts|learnloop.attempts.attempts]] — imports `module`; statically calls `door_record`
- [[Reference/Modules/learnloop/attempts/cold_outcomes|learnloop.attempts.cold_outcomes]] — imports `refusal_decided`; statically calls `refusal_decided`
- [[Reference/Modules/learnloop/attempts/delayed_check_exposure|learnloop.attempts.delayed_check_exposure]] — imports `module`; statically calls `PrimingFact`, `evaluate_quietly`, `lessons_in`, `unopened_rows`, `with_delayed`
- [[Reference/Modules/learnloop/attempts/reveal_decisions|learnloop.attempts.reveal_decisions]] — imports `module`; statically calls `payload_facts`, `replayed_facts`
- [[Reference/Modules/learnloop/teacher/lesson_reply_report|learnloop.teacher.lesson_reply_report]] — imports `module`; statically calls `lessons_in`, `unopened_rows`
- [[Reference/Modules/learnloop_sidecar/handlers/serializers|learnloop_sidecar.handlers.serializers]] — imports `recorded_lesson_reply_primed`; statically calls `recorded_lesson_reply_primed`
- [[Reference/Modules/learnloop_sidecar/lesson_reply_line|learnloop_sidecar.lesson_reply_line]] — imports `module`; statically calls `sufficient_alone`

## Dependencies

### LearnLoop dependencies

- [[Reference/Modules/learnloop/db/lesson_replies|learnloop.db.lesson_replies]] — imports `module`; calls `lesson_of`, `opening`
- [[Reference/Modules/learnloop/serve_eligibility|learnloop.serve_eligibility]] — imports `module`; calls `submit_exposure`

### Platform and third-party dependencies

- Standard library: `__future__`, `collections`, `dataclasses`, `json`, `logging`, `math`, `typing`
- Third party: none imported directly

## Larger workflow participation

Use this module in context through:

- [[Process Model Output]]
- [[Inspect Persistent State]]

Static participation evidence comes from [[Reference/Modules/learnloop/attempts/attempts|learnloop.attempts.attempts]], [[Reference/Modules/learnloop/attempts/cold_outcomes|learnloop.attempts.cold_outcomes]], [[Reference/Modules/learnloop/attempts/delayed_check_exposure|learnloop.attempts.delayed_check_exposure]], [[Reference/Modules/learnloop/attempts/reveal_decisions|learnloop.attempts.reveal_decisions]], [[Reference/Modules/learnloop/teacher/lesson_reply_report|learnloop.teacher.lesson_reply_report]] and 2 more.

The workflow notes own end-to-end sequencing; this reference owns only the module-level source map, contracts, and change surface.

## Tests that define behavior

- [tests/test_lesson_reply_priming.py](../../../../../../tests/test_lesson_reply_priming.py) — direct import
  - `test_a_delayed_answer_found_exposed_by_an_unopened_reply_on_a_sibling_item_is_recorded_decided`
  - `test_a_draft_the_learner_primed_records_nothing`
  - `test_a_failed_after_close_read_records_unknown_never_decided`
  - `test_a_failed_opening_read_records_unknown_and_the_answer_is_still_recorded`
  - `test_a_lesson_that_records_no_intervals_is_unknown_unless_the_rest_already_decided_it`
  - `test_a_reply_opened_before_the_answer_decides_nothing`
  - `test_a_submissions_own_disclosure_is_never_counted_and_another_is`
  - `test_an_answer_nothing_primed_keeps_its_payload_unchanged`
  - `test_an_answer_on_a_check_an_earlier_event_ended_records_unknown`
  - `test_an_answer_primed_by_both_routes_counts_only_when_both_are_decided`
  - `test_an_exempt_display_of_a_lesson_without_intervals_is_no_reason_for_unknown`
  - `test_an_opened_sibling_reply_records_the_delayed_priming_not_decided`
  - `test_another_lessons_unopened_check_on_the_topic_decides_a_retaught_exposure`
  - `test_priming_that_holds_without_them_is_recorded_not_decided`
  - `test_priming_that_unopened_rows_alone_tipped_is_recorded_decided`
  - `test_protected_feedback_never_says_a_lesson_reply_covered_the_answer`
  - `test_replay_carries_the_recorded_priming_facts_verbatim`
  - `test_rows_arriving_during_grading_never_change_what_the_door_recorded`
  - `test_the_committing_lessons_display_on_the_checks_own_item_counts_and_its_topic_displays_do_not`
  - `test_the_counterfactual_keeps_a_separately_sufficient_verdict_and_routine_coverage`
  - `test_the_delayed_record_reads_at_the_instant_the_decision_read`
  - `test_the_door_records_the_counted_ids_and_the_application_keeps_them_when_the_door_primed`
- [tests/test_lesson_reply_report.py](../../../../../../tests/test_lesson_reply_report.py) — direct import
  - `test_a_check_and_its_later_primed_answer_appear_in_both_lists_and_the_words_say_not_to_add_them`
  - `test_an_attempt_recorded_decided_is_counted_once_however_many_lessons_and_rows`
  - `test_an_attempt_with_a_hint_is_help_even_when_the_door_recorded_a_lesson_reply_deciding_it`
  - `test_no_route_on_an_answer_to_a_check_ended_earlier_or_an_unreadable_payload_cannot_be_attributed`
  - `test_recorded_not_decided_help_unknown_before_the_record_and_other_writers_are_each_shown_with_their_count`

## Modification guidance

- Change lesson priming policy here when attempts owns the invariant; expose cross-domain use through public names and avoid new private or function-local dependency edges.
- Run the directly importing tests below, then the architecture/import-linter checks when imports or public ownership change.
- Treat `__all__` as an intentional compatibility surface and update consumers and documentation when it changes.

### Regeneration and review checklist

1. Modify [src/learnloop/attempts/lesson_priming.py](../../../../../../src/learnloop/attempts/lesson_priming.py) and its owning tests.
2. Regenerate [[Module Catalog]] so imports, symbols, source provenance, and test anchors remain current.
3. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_validate.py`.
4. If ownership or workflow behavior changed, update the linked canonical concept or workflow note—not a duplicate explanation here.
