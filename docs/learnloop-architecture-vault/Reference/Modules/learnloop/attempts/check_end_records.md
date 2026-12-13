---
title: "learnloop.attempts.check_end_records"
type: "module-reference"
status: "current"
refactor_status: "ACTIVE"
version: "1.0.0"
source_path: "src/learnloop/attempts/check_end_records.py"
source_paths:
  - "src/learnloop/attempts/check_end_records.py"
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
  - "learnloop.attempts.check_end_records module"
  - "src/learnloop/attempts/check_end_records.py"
tags:
  - "docs/module"
  - "architecture/reference"
  - "refactor/active"
  - "layer/domain"
  - "package/learnloop-attempts"
---

# `learnloop.attempts.check_end_records`

> [!info] Generated source reference
> Facts in this note are generated from the Python AST and repository tests, at the commit in [[Reference/_generated|Generated Reference Provenance]]. Purpose and change guidance are conservative inferences from those facts. Regenerate with `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_generate.py`; do not hand-edit generated sections.

Up: [[Reference/Modules/learnloop/attempts/_package|learnloop.attempts]] · Root: [[Module Catalog]] · Jump to [[#Public API|API]], [[#Who imports or calls it|callers]], [[#Tests that define behavior|tests]], or [[#Modification guidance|change guidance]].

## Why this module exists

`learnloop.attempts.check_end_records` exists within [[Reference/Modules/learnloop/attempts/_package|learnloop.attempts]] to own the behavior summarized by its module contract: What ended a check on your own before any attempt, as decision records (ADR-017).

The authoritative system-level explanation remains in [[Learning System]]; this note records where this source module participates rather than restating those concepts.

^module-purpose

## Source facts

| Fact | Value |
|---|---|
| Source | [src/learnloop/attempts/check_end_records.py](../../../../../../src/learnloop/attempts/check_end_records.py) |
| Source lines | 414 |
| Owning package | [[Reference/Modules/learnloop/attempts/_package|learnloop.attempts]] |
| Architecture layer | `domain` |
| Refactor status | `ACTIVE` |

## Public API

- `row_class(source_kind: Any, basis: Any) -> str` ([source](../../../../../../src/learnloop/attempts/check_end_records.py), line 98) — The cause class of one counted row, from its ``source_kind`` and ``basis`` alone (pure).
- `cause_classes(rule: Any, rows: Iterable[tuple[Any, Any]]=(), *, retaught: bool=False, screen: Mapping[str, Any] | None=None) -> tuple[str, ...]` ([source](../../../../../../src/learnloop/attempts/check_end_records.py), line 109) — The classes of cause behind an end (pure): each counted row's (:func:`row_class` of ``(source_kind, basis)``), re-teaching when another lesson's check counted, and for a screen's gate or a publication what the rule itself names.
- `row_kinds(connection: Any, row_ids: Iterable[Any]) -> dict[str, tuple[Any, Any]]` ([source](../../../../../../src/learnloop/attempts/check_end_records.py), line 147) — ``id -> (source_kind, basis)`` for reveal rows and reveal verdicts (a verdict stands in for its display, so it takes that display's kind), read by id.
- `event_id(connection: Any, *, lesson_id: str, node_id: str, purpose: str, event: str) -> str | None` ([source](../../../../../../src/learnloop/attempts/check_end_records.py), line 169) — The id of a check's event of that kind (at most one per kind and check), for the record's ``detail_id``.
- `capped(values: Iterable[Any], *, limit: int=provenance.MAX_ALTERNATIVES) -> tuple[list[str], int]` ([source](../../../../../../src/learnloop/attempts/check_end_records.py), line 195) — The first ``limit`` ids as a record keeps them (``provenance.ref``), and how many more there were.
- `exposure_end(*, writer: str, rule: Any, item_id: Any, lesson_id: Any, node_id: Any, learning_object_id: Any, reading: Any=None, kinds: Mapping[str, tuple[Any, Any]] | None=None, now: Any=None, since: Any=None, algorithm_version: Any=None, error: BaseException | None=None) -> DecisionRecord` ([source](../../../../../../src/learnloop/attempts/check_end_records.py), line 225) — A generated delayed check withdrawn because its topic was shown since its commitment (or re-taught), by the worker, a door or the serving build: the rule the end stored (``rule``) and the exposure rule read once at the same instant (``reading``, an ``ExposureReading``): every br…
- `publication_end(*, item_id: Any, lesson_id: Any, node_id: Any, learning_object_id: Any, claimed_turn: Any, latest_turn: Any, at: Any, algorithm_version: Any=None) -> DecisionRecord` ([source](../../../../../../src/learnloop/attempts/check_end_records.py), line 261) — A claimed check the serving build never published because its lesson went on after the screen the claim recorded: the turn claimed and the lesson's latest turn then.
- `screen_end(*, writer: str, gate: Any, item_id: Any, lesson_id: Any, node_id: Any, learning_object_id: Any, receipt: Mapping[str, Any] | None, turn_read: Any, last_passing_turn: Any=None, at: Any=None, algorithm_version: Any=None, error: BaseException | None=None) -> DecisionRecord` ([source](../../../../../../src/learnloop/attempts/check_end_records.py), line 276) — A generated check refused by its screen (at serve: ``exposed``; at the close: ``missing``): the gate, the lesson turn the screen read and, at serve, the turn of its latest passing screen before it.
- `eligibility_facts(decision: Any, *, ids_kept: int) -> dict[str, Any]` ([source](../../../../../../src/learnloop/attempts/check_end_records.py), line 313) — The facts of a planned cold check the serve could not take cold (``serve_eligibility.EligibilityDecision`` or its ``record()``), as the daily plan's record keeps them: verdict, request, holds, total, rows and tasks.
- `serve_eligibility(decision: Any, *, block_id: Any, displaced: bool, ids_kept: int) -> DecisionRecord` ([source](../../../../../../src/learnloop/attempts/check_end_records.py), line 339) — A planned cold check the serve could not take cold: displaced from its block, or served as ordinary practice with its task re-timed.
- `certification_withdrawal(decision: Mapping[str, Any] | None, *, task_id: Any, task_kind: Any, item_id: Any, reason: Any, reveal_event_ids: Sequence[Any], kinds: Mapping[str, tuple[Any, Any]] | None=None, error: BaseException | None=None) -> DecisionRecord` ([source](../../../../../../src/learnloop/attempts/check_end_records.py), line 357) — A certification probe the cold lane withdrew (its task expires): the eligibility decision it acted on, in the serve-eligibility record's shape, with its ``at``, every row id it named (the overflow counted) and the causes.
- `write(repository: Any, record: DecisionRecord | None) -> str | None` ([source](../../../../../../src/learnloop/attempts/check_end_records.py), line 384) — Write ``record`` through ``repository`` (in the caller's transaction when one is open); its id, or None.
- `quietly(build: Any, fallback: Any=None) -> DecisionRecord | None` ([source](../../../../../../src/learnloop/attempts/check_end_records.py), line 393) — ``build()``, or ``fallback(error)`` when it raises (a record carrying the error), or None.

### Module constants

- `KIND` ([src/learnloop/attempts/check_end_records.py](../../../../../../src/learnloop/attempts/check_end_records.py), line 36)
- `WORKER` ([src/learnloop/attempts/check_end_records.py](../../../../../../src/learnloop/attempts/check_end_records.py), line 40)
- `DOOR` ([src/learnloop/attempts/check_end_records.py](../../../../../../src/learnloop/attempts/check_end_records.py), line 42)
- `SERVING_BUILD` ([src/learnloop/attempts/check_end_records.py](../../../../../../src/learnloop/attempts/check_end_records.py), line 44)
- `SCREEN_AT_SERVE` ([src/learnloop/attempts/check_end_records.py](../../../../../../src/learnloop/attempts/check_end_records.py), line 46)
- `SCREEN_AT_CLOSE` ([src/learnloop/attempts/check_end_records.py](../../../../../../src/learnloop/attempts/check_end_records.py), line 48)
- `CERTIFICATION_WITHDRAWAL` ([src/learnloop/attempts/check_end_records.py](../../../../../../src/learnloop/attempts/check_end_records.py), line 50)
- `WRITERS` ([src/learnloop/attempts/check_end_records.py](../../../../../../src/learnloop/attempts/check_end_records.py), line 51)
- `BRANCHES` ([src/learnloop/attempts/check_end_records.py](../../../../../../src/learnloop/attempts/check_end_records.py), line 54)
- `LESSON_REPLY` ([src/learnloop/attempts/check_end_records.py](../../../../../../src/learnloop/attempts/check_end_records.py), line 59)
- `TUTOR_ANSWER` ([src/learnloop/attempts/check_end_records.py](../../../../../../src/learnloop/attempts/check_end_records.py), line 61)
- `READER_PASSAGE` ([src/learnloop/attempts/check_end_records.py](../../../../../../src/learnloop/attempts/check_end_records.py), line 63)
- `FEEDBACK_DISPLAY` ([src/learnloop/attempts/check_end_records.py](../../../../../../src/learnloop/attempts/check_end_records.py), line 65)
- `REPAIR` ([src/learnloop/attempts/check_end_records.py](../../../../../../src/learnloop/attempts/check_end_records.py), line 67)
- `HELP` ([src/learnloop/attempts/check_end_records.py](../../../../../../src/learnloop/attempts/check_end_records.py), line 69)
- `RE_TEACHING` ([src/learnloop/attempts/check_end_records.py](../../../../../../src/learnloop/attempts/check_end_records.py), line 71)
- `SCREEN_LIMIT` ([src/learnloop/attempts/check_end_records.py](../../../../../../src/learnloop/attempts/check_end_records.py), line 73)
- `LINEAGE` ([src/learnloop/attempts/check_end_records.py](../../../../../../src/learnloop/attempts/check_end_records.py), line 75)
- `OWN_CHECK` ([src/learnloop/attempts/check_end_records.py](../../../../../../src/learnloop/attempts/check_end_records.py), line 77)
- `PRACTISED` ([src/learnloop/attempts/check_end_records.py](../../../../../../src/learnloop/attempts/check_end_records.py), line 79)
- `UNCLASSIFIED` ([src/learnloop/attempts/check_end_records.py](../../../../../../src/learnloop/attempts/check_end_records.py), line 81)
- `_HELP_BASES` ([src/learnloop/attempts/check_end_records.py](../../../../../../src/learnloop/attempts/check_end_records.py), line 85)
- `_KIND_CLASSES` ([src/learnloop/attempts/check_end_records.py](../../../../../../src/learnloop/attempts/check_end_records.py), line 86)
- `LESSON_WENT_ON` ([src/learnloop/attempts/check_end_records.py](../../../../../../src/learnloop/attempts/check_end_records.py), line 93)
- `PRACTISED_SINCE_SCHEDULED` ([src/learnloop/attempts/check_end_records.py](../../../../../../src/learnloop/attempts/check_end_records.py), line 95)
- `RETAUGHT_SINCE` ([src/learnloop/attempts/check_end_records.py](../../../../../../src/learnloop/attempts/check_end_records.py), line 96)

### Explicit exports

`__all__` declares:

- `BRANCHES`
- `CERTIFICATION_WITHDRAWAL`
- `DOOR`
- `FEEDBACK_DISPLAY`
- `HELP`
- `KIND`
- `LESSON_REPLY`
- `LINEAGE`
- `OWN_CHECK`
- `PRACTISED`
- `READER_PASSAGE`
- `REPAIR`
- `RE_TEACHING`
- `SCREEN_AT_CLOSE`
- `SCREEN_AT_SERVE`
- `SCREEN_LIMIT`
- `SERVING_BUILD`
- `TUTOR_ANSWER`
- `UNCLASSIFIED`
- `WORKER`
- `WRITERS`
- `capped`
- `cause_classes`
- `certification_withdrawal`
- `eligibility_facts`
- `event_id`
- `exposure_end`
- `publication_end`
- `quietly`
- `row_class`
- `row_kinds`
- `screen_end`
- `serve_eligibility`
- `write`

## Internal implementation anchors

- `_chunks(values: Sequence[str], size: int=500) -> Iterable[list[str]]` ([source](../../../../../../src/learnloop/attempts/check_end_records.py), line 142)
- `_code(value: Any) -> str | None` ([source](../../../../../../src/learnloop/attempts/check_end_records.py), line 181)
- `_number(value: Any) -> float | int | None` ([source](../../../../../../src/learnloop/attempts/check_end_records.py), line 185)
- `_compact(values: Mapping[str, Any]) -> dict[str, Any]` ([source](../../../../../../src/learnloop/attempts/check_end_records.py), line 191)
- `_ids_fact(facts: dict[str, Any], name: str, values: Iterable[Any]) -> None` ([source](../../../../../../src/learnloop/attempts/check_end_records.py), line 202)
- `_check_facts(*, lesson_id: Any, node_id: Any, learning_object_id: Any) -> dict[str, Any]` ([source](../../../../../../src/learnloop/attempts/check_end_records.py), line 210)
- `_failed(record: DecisionRecord, error: BaseException) -> DecisionRecord` ([source](../../../../../../src/learnloop/attempts/check_end_records.py), line 215)
- `_where(value: Any) -> str | None` ([source](../../../../../../src/learnloop/attempts/check_end_records.py), line 219)
- `_get(decision: Any, name: str) -> Any` ([source](../../../../../../src/learnloop/attempts/check_end_records.py), line 307)

## Who imports or calls it

> [!note] Static evidence boundary
> “Calls” below means a direct call through a statically imported name that the AST can resolve. Registry, entry-point, reflection, and string-based dispatch can add runtime consumers.

- [[Reference/Modules/learnloop/daily_plan/plan_records|learnloop.daily_plan.plan_records]] — imports `module`; statically calls `serve_eligibility`
- [[Reference/Modules/learnloop/diagnosis/remediation|learnloop.diagnosis.remediation]] — imports `module`; statically calls `certification_withdrawal`, `quietly`, `row_kinds`, `write`
- [[Reference/Modules/learnloop/scheduling/lesson_delayed|learnloop.scheduling.lesson_delayed]] — imports `module`; statically calls `event_id`, `exposure_end`, `quietly`, `row_kinds`, `write`
- [[Reference/Modules/learnloop/scheduling/lesson_delayed_serve|learnloop.scheduling.lesson_delayed_serve]] — imports `module`; statically calls `publication_end`, `quietly`
- [[Reference/Modules/learnloop/teacher/delayed_generated|learnloop.teacher.delayed_generated]] — imports `module`; statically calls `quietly`, `screen_end`

## Dependencies

### LearnLoop dependencies

- [[Reference/Modules/learnloop/provenance|learnloop.provenance]] — imports `DecisionRecord`, `module`; calls `DecisionRecord`, `is_code`, `ref`, `where`, `write_through`

### Platform and third-party dependencies

- Standard library: `__future__`, `collections`, `dataclasses`, `math`, `sqlite3`, `typing`
- Third party: none imported directly

## Larger workflow participation

Use this module in context through:

- [[Process Model Output]]
- [[Inspect Persistent State]]

Static participation evidence comes from [[Reference/Modules/learnloop/daily_plan/plan_records|learnloop.daily_plan.plan_records]], [[Reference/Modules/learnloop/diagnosis/remediation|learnloop.diagnosis.remediation]], [[Reference/Modules/learnloop/scheduling/lesson_delayed|learnloop.scheduling.lesson_delayed]], [[Reference/Modules/learnloop/scheduling/lesson_delayed_serve|learnloop.scheduling.lesson_delayed_serve]], [[Reference/Modules/learnloop/teacher/delayed_generated|learnloop.teacher.delayed_generated]].

The workflow notes own end-to-end sequencing; this reference owns only the module-level source map, contracts, and change surface.

## Tests that define behavior

- [tests/test_check_end_records.py](../../../../../../tests/test_check_end_records.py) — direct import
  - `test_a_certification_withdrawal_writes_the_decision_it_acted_on`
  - `test_a_claimed_check_whose_lesson_went_on_records_the_turns`
  - `test_a_door_records_the_cause_it_never_stored_before`
  - `test_a_record_that_cannot_be_written_never_changes_the_end`
  - `test_a_screen_at_serve_records_the_turn_it_read_and_its_last_passing_turn`
  - `test_a_screen_at_the_close_records_its_gate_and_the_lessons_last_turn`
  - `test_each_row_kind_that_occurs_has_its_class`
  - `test_the_rule_codes_the_classes_read_are_the_writers_own`
  - `test_the_screen_gates_and_withdrawal_reasons_have_their_classes`
  - `test_the_serving_build_records_its_exposure`
  - `test_the_stage_records_read_only_sql_counts_ends_by_writer_branch_and_cause`
  - `test_the_worker_records_every_holding_branch_with_the_rows_each_counted`
  - `test_why_item_shows_the_records_by_subject`
  - `test_writing_a_record_draws_no_id_from_the_decisions_stream`
- [tests/test_provenance.py](../../../../../../tests/test_provenance.py) — direct import
  - `test_a_rebuild_never_calls_the_record_and_keeps_its_rows`

## Modification guidance

- Change check end records policy here when attempts owns the invariant; expose cross-domain use through public names and avoid new private or function-local dependency edges.
- Run the directly importing tests below, then the architecture/import-linter checks when imports or public ownership change.
- Treat `__all__` as an intentional compatibility surface and update consumers and documentation when it changes.

### Regeneration and review checklist

1. Modify [src/learnloop/attempts/check_end_records.py](../../../../../../src/learnloop/attempts/check_end_records.py) and its owning tests.
2. Regenerate [[Module Catalog]] so imports, symbols, source provenance, and test anchors remain current.
3. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_validate.py`.
4. If ownership or workflow behavior changed, update the linked canonical concept or workflow note—not a duplicate explanation here.
