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
| Source lines | 515 |
| Owning package | [[Reference/Modules/learnloop/attempts/_package|learnloop.attempts]] |
| Architecture layer | `domain` |
| Refactor status | `ACTIVE` |

## Public API

- `row_class(source_kind: Any, basis: Any) -> str` ([source](../../../../../../src/learnloop/attempts/check_end_records.py), line 121) — The cause class of one counted row, from its ``source_kind`` and ``basis`` alone (pure).
- `cause_classes(rule: Any, rows: Iterable[tuple[Any, Any]]=(), *, retaught: bool=False, screen: Mapping[str, Any] | None=None) -> tuple[str, ...]` ([source](../../../../../../src/learnloop/attempts/check_end_records.py), line 132) — The classes of cause behind an end (pure): each counted row's (:func:`row_class` of ``(source_kind, basis)``), re-teaching when another lesson's check counted, and for a screen's gate or a publication what the rule itself names.
- `row_kinds(connection: Any, row_ids: Iterable[Any]) -> dict[str, tuple[Any, Any]]` ([source](../../../../../../src/learnloop/attempts/check_end_records.py), line 165) — ``id -> (source_kind, basis)`` for at most :data:`provenance.MAX_ALTERNATIVES` reveal rows or verdicts (a verdict stands in for its display, so it takes that display's kind), read by id.
- `event_row(connection: Any, *, lesson_id: str, node_id: str, purpose: str, event: str) -> tuple[str, str] | None` ([source](../../../../../../src/learnloop/attempts/check_end_records.py), line 189) — ``(id, created_at)`` of a check's event of that kind (at most one per kind and check): the record points at it and, where it names no instant of its own, takes the event's.
- `capped(values: Iterable[Any], *, limit: int=provenance.MAX_ALTERNATIVES) -> tuple[list[str], int]` ([source](../../../../../../src/learnloop/attempts/check_end_records.py), line 216) — The first ``limit`` ids as a record keeps them (``provenance.ref``), and how many more there were.
- `exposure_end(*, writer: str, rule: Any, item_id: Any, lesson_id: Any, node_id: Any, learning_object_id: Any, observed: Mapping[str, Any] | None, algorithm_version: Any=None) -> DecisionRecord` ([source](../../../../../../src/learnloop/attempts/check_end_records.py), line 255) — A generated delayed check withdrawn because its topic was shown since its commitment (or re-taught), by the worker, a door or the serving build, from what its deciding read saw (``observed``, ``topic_exposure``'s): the branch that decided (``deciding_branch``) and the ids it cou…
- `publication_end(*, item_id: Any, lesson_id: Any, node_id: Any, learning_object_id: Any, claimed_turn: Any, latest_turn: Any, displayed_after_claim: bool | None, at: Any, algorithm_version: Any=None, error: BaseException | None=None) -> DecisionRecord` ([source](../../../../../../src/learnloop/attempts/check_end_records.py), line 321) — A claimed check the serving build never published because its lesson's journal moved after the screen the claim recorded: the turn claimed, the latest turn then, and whether a displayed turn followed the claim (``lesson_reply`` when one did; ``journal_advanced`` when only bookke…
- `inputs_comparison(current: Mapping[str, Any] | None, passing: Mapping[str, Any] | None) -> str` ([source](../../../../../../src/learnloop/attempts/check_end_records.py), line 341) — How a refusing screen's input fingerprint compares with its latest passing screen's: the same digest of the same version means only the lesson's text differed between them; anything else (no passing screen, one from before fingerprints, another version or source, a different dig…
- `screen_end(*, writer: str, gate: Any, item_id: Any, lesson_id: Any, node_id: Any, learning_object_id: Any, receipt: Mapping[str, Any] | None, turn_read: Any, last_passing_turn: Any=None, last_passing_inputs: Mapping[str, Any] | None=None, algorithm_version: Any=None, error: BaseException | None=None) -> DecisionRecord` ([source](../../../../../../src/learnloop/attempts/check_end_records.py), line 352) — A generated check refused by its screen (at serve: ``exposed``; at the close: ``missing``): the gate, the lesson turn the screen read, at serve the turn of its latest passing screen before it, the fingerprint of the non-transcript inputs it compared (the receipt's ``inputs``: ca…
- `eligibility_facts(decision: Any, *, ids_kept: int, count_overflow: bool=False) -> dict[str, Any]` ([source](../../../../../../src/learnloop/attempts/check_end_records.py), line 396) — The facts of a planned cold check the serve could not take cold (``serve_eligibility.EligibilityDecision`` or its ``record()``), as the daily plan's record keeps them: verdict, request, holds, total, rows and tasks.
- `serve_eligibility(decision: Any, *, block_id: Any, displaced: bool, ids_kept: int) -> DecisionRecord` ([source](../../../../../../src/learnloop/attempts/check_end_records.py), line 424) — A planned cold check the serve could not take cold: displaced from its block, or served as ordinary practice with its task re-timed.
- `certification_withdrawal(decision: Mapping[str, Any] | None, *, task_id: Any, task_kind: Any, item_id: Any, reason: Any, reveal_event_ids: Sequence[Any], kinds: Mapping[str, tuple[Any, Any]] | None=None, error: BaseException | None=None) -> DecisionRecord` ([source](../../../../../../src/learnloop/attempts/check_end_records.py), line 442) — A certification probe the cold lane withdrew (its task expires), from this task's own reason and evidence.
- `write(repository: Any, record: DecisionRecord | None) -> str | None` ([source](../../../../../../src/learnloop/attempts/check_end_records.py), line 477) — Write ``record`` through ``repository``, in a savepoint of the caller's transaction when one is open; its id, or None.
- `quietly(build: Any, fallback: Any=None) -> Any` ([source](../../../../../../src/learnloop/attempts/check_end_records.py), line 486) — ``build()``, or ``fallback(error)`` when it raises (a record carrying the error), or None.
- `record_quietly(repository: Any, build: Any, fallback: Any=None) -> str | None` ([source](../../../../../../src/learnloop/attempts/check_end_records.py), line 500) — The whole optional recording of an end: ``build()`` (or ``fallback(error)``) and its write, one call that never raises, so not even building the arguments can fail the end.

### Module constants

- `KIND` ([src/learnloop/attempts/check_end_records.py](../../../../../../src/learnloop/attempts/check_end_records.py), line 50)
- `WORKER` ([src/learnloop/attempts/check_end_records.py](../../../../../../src/learnloop/attempts/check_end_records.py), line 54)
- `DOOR` ([src/learnloop/attempts/check_end_records.py](../../../../../../src/learnloop/attempts/check_end_records.py), line 56)
- `SERVING_BUILD` ([src/learnloop/attempts/check_end_records.py](../../../../../../src/learnloop/attempts/check_end_records.py), line 58)
- `SCREEN_AT_SERVE` ([src/learnloop/attempts/check_end_records.py](../../../../../../src/learnloop/attempts/check_end_records.py), line 60)
- `SCREEN_AT_CLOSE` ([src/learnloop/attempts/check_end_records.py](../../../../../../src/learnloop/attempts/check_end_records.py), line 62)
- `CERTIFICATION_WITHDRAWAL` ([src/learnloop/attempts/check_end_records.py](../../../../../../src/learnloop/attempts/check_end_records.py), line 64)
- `WRITERS` ([src/learnloop/attempts/check_end_records.py](../../../../../../src/learnloop/attempts/check_end_records.py), line 65)
- `BRANCHES` ([src/learnloop/attempts/check_end_records.py](../../../../../../src/learnloop/attempts/check_end_records.py), line 68)
- `LESSON_REPLY` ([src/learnloop/attempts/check_end_records.py](../../../../../../src/learnloop/attempts/check_end_records.py), line 73)
- `TUTOR_ANSWER` ([src/learnloop/attempts/check_end_records.py](../../../../../../src/learnloop/attempts/check_end_records.py), line 75)
- `READER_PASSAGE` ([src/learnloop/attempts/check_end_records.py](../../../../../../src/learnloop/attempts/check_end_records.py), line 77)
- `FEEDBACK_DISPLAY` ([src/learnloop/attempts/check_end_records.py](../../../../../../src/learnloop/attempts/check_end_records.py), line 79)
- `REPAIR` ([src/learnloop/attempts/check_end_records.py](../../../../../../src/learnloop/attempts/check_end_records.py), line 81)
- `HELP` ([src/learnloop/attempts/check_end_records.py](../../../../../../src/learnloop/attempts/check_end_records.py), line 83)
- `RE_TEACHING` ([src/learnloop/attempts/check_end_records.py](../../../../../../src/learnloop/attempts/check_end_records.py), line 85)
- `SCREEN_LIMIT` ([src/learnloop/attempts/check_end_records.py](../../../../../../src/learnloop/attempts/check_end_records.py), line 87)
- `LINEAGE` ([src/learnloop/attempts/check_end_records.py](../../../../../../src/learnloop/attempts/check_end_records.py), line 89)
- `OWN_CHECK` ([src/learnloop/attempts/check_end_records.py](../../../../../../src/learnloop/attempts/check_end_records.py), line 91)
- `PRACTISED` ([src/learnloop/attempts/check_end_records.py](../../../../../../src/learnloop/attempts/check_end_records.py), line 93)
- `JOURNAL_ADVANCED` ([src/learnloop/attempts/check_end_records.py](../../../../../../src/learnloop/attempts/check_end_records.py), line 95)
- `UNCLASSIFIED` ([src/learnloop/attempts/check_end_records.py](../../../../../../src/learnloop/attempts/check_end_records.py), line 97)
- `_HELP_BASES` ([src/learnloop/attempts/check_end_records.py](../../../../../../src/learnloop/attempts/check_end_records.py), line 101)
- `_KIND_CLASSES` ([src/learnloop/attempts/check_end_records.py](../../../../../../src/learnloop/attempts/check_end_records.py), line 102)
- `LESSON_WENT_ON` ([src/learnloop/attempts/check_end_records.py](../../../../../../src/learnloop/attempts/check_end_records.py), line 109)
- `PRACTISED_SINCE_SCHEDULED` ([src/learnloop/attempts/check_end_records.py](../../../../../../src/learnloop/attempts/check_end_records.py), line 111)
- `RETAUGHT_SINCE` ([src/learnloop/attempts/check_end_records.py](../../../../../../src/learnloop/attempts/check_end_records.py), line 112)
- `COLD_CHECK_ANSWER_SHOWN` ([src/learnloop/attempts/check_end_records.py](../../../../../../src/learnloop/attempts/check_end_records.py), line 114)
- `UNKNOWN_ALONE` ([src/learnloop/attempts/check_end_records.py](../../../../../../src/learnloop/attempts/check_end_records.py), line 116)

### Explicit exports

`__all__` declares:

- `BRANCHES`
- `CERTIFICATION_WITHDRAWAL`
- `COLD_CHECK_ANSWER_SHOWN`
- `DOOR`
- `FEEDBACK_DISPLAY`
- `HELP`
- `INPUTS_DIFFERENT`
- `INPUTS_SAME`
- `INPUTS_UNKNOWN`
- `JOURNAL_ADVANCED`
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
- `UNKNOWN_ALONE`
- `WORKER`
- `WRITERS`
- `capped`
- `cause_classes`
- `certification_withdrawal`
- `eligibility_facts`
- `event_row`
- `exposure_end`
- `inputs_comparison`
- `publication_end`
- `quietly`
- `record_quietly`
- `row_class`
- `row_kinds`
- `screen_end`
- `serve_eligibility`
- `write`

## Internal implementation anchors

- `_code(value: Any) -> str | None` ([source](../../../../../../src/learnloop/attempts/check_end_records.py), line 202)
- `_number(value: Any) -> float | int | None` ([source](../../../../../../src/learnloop/attempts/check_end_records.py), line 206)
- `_compact(values: Mapping[str, Any]) -> dict[str, Any]` ([source](../../../../../../src/learnloop/attempts/check_end_records.py), line 212)
- `_ids_fact(facts: dict[str, Any], name: str, values: Iterable[Any], *, count: int | None=None) -> None` ([source](../../../../../../src/learnloop/attempts/check_end_records.py), line 223) — ``values`` under ``name``, capped, and ``<name>_overflow`` when more were found (``count``: how many there were in all, when the caller read only the first ones).
- `_check_facts(*, lesson_id: Any, node_id: Any, learning_object_id: Any) -> dict[str, Any]` ([source](../../../../../../src/learnloop/attempts/check_end_records.py), line 236)
- `_failed(record: DecisionRecord, error: BaseException) -> DecisionRecord` ([source](../../../../../../src/learnloop/attempts/check_end_records.py), line 241)
- `_where(value: Any) -> str | None` ([source](../../../../../../src/learnloop/attempts/check_end_records.py), line 245)
- `_versions(algorithm_version: Any) -> dict[str, Any]` ([source](../../../../../../src/learnloop/attempts/check_end_records.py), line 251)
- `_later_facts(observed: Mapping[str, Any]) -> dict[str, Any]` ([source](../../../../../../src/learnloop/attempts/check_end_records.py), line 297) — The branches after the deciding one, as a writer ending the check read them (``observed["later"]``): ``also_held`` and ``did_not_hold`` by name, each one's ids capped with their overflow, and ``decided_alone``: true when every later branch was read and none held, false when one…
- `_get(decision: Any, name: str) -> Any` ([source](../../../../../../src/learnloop/attempts/check_end_records.py), line 390)

## Who imports or calls it

> [!note] Static evidence boundary
> “Calls” below means a direct call through a statically imported name that the AST can resolve. Registry, entry-point, reflection, and string-based dispatch can add runtime consumers.

- [[Reference/Modules/learnloop/daily_plan/plan_records|learnloop.daily_plan.plan_records]] — imports `module`; statically calls `serve_eligibility`
- [[Reference/Modules/learnloop/diagnosis/remediation|learnloop.diagnosis.remediation]] — imports `module`; statically calls `certification_withdrawal`, `record_quietly`, `row_kinds`
- [[Reference/Modules/learnloop/scheduling/lesson_delayed|learnloop.scheduling.lesson_delayed]] — imports `module`; statically calls `event_row`, `exposure_end`, `quietly`, `record_quietly`
- [[Reference/Modules/learnloop/scheduling/lesson_delayed_serve|learnloop.scheduling.lesson_delayed_serve]] — imports `module`; statically calls `publication_end`
- [[Reference/Modules/learnloop/teacher/delayed_generated|learnloop.teacher.delayed_generated]] — imports `module`; statically calls `quietly`, `screen_end`
- [[Reference/Modules/learnloop/teacher/lesson_reply_report|learnloop.teacher.lesson_reply_report]] — imports `module`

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

Static participation evidence comes from [[Reference/Modules/learnloop/daily_plan/plan_records|learnloop.daily_plan.plan_records]], [[Reference/Modules/learnloop/diagnosis/remediation|learnloop.diagnosis.remediation]], [[Reference/Modules/learnloop/scheduling/lesson_delayed|learnloop.scheduling.lesson_delayed]], [[Reference/Modules/learnloop/scheduling/lesson_delayed_serve|learnloop.scheduling.lesson_delayed_serve]], [[Reference/Modules/learnloop/teacher/delayed_generated|learnloop.teacher.delayed_generated]] and 1 more.

The workflow notes own end-to-end sequencing; this reference owns only the module-level source map, contracts, and change surface.

## Tests that define behavior

- [tests/check_end_records_helpers.py](../../../../../../tests/check_end_records_helpers.py) — direct import
- [tests/test_check_end_records.py](../../../../../../tests/test_check_end_records.py) — direct import
  - `test_a_cause_arriving_after_the_decision_is_not_attributed_to_it`
  - `test_a_certification_withdrawal_for_an_answer_shown_records_its_rows_as_its_causes`
  - `test_a_claimed_check_whose_journal_moved_names_a_reply_only_when_one_was_displayed`
  - `test_a_committing_lessons_reply_on_the_checks_own_item_decides_alone`
  - `test_a_door_records_the_cause_it_never_stored_before`
  - `test_a_failed_read_for_the_record_records_the_error_and_the_end_stands`
  - `test_a_later_branch_whose_read_fails_leaves_decided_alone_unknown_and_the_end_standing`
  - `test_a_topic_decision_names_the_branch_read_before_it_and_its_total`
  - `test_capped_certification_lists_count_what_they_leave_out`
  - `test_each_row_kind_that_occurs_has_its_class`
  - `test_mixed_certification_tasks_keep_another_tasks_rows_as_context_only`
  - `test_rebuild_replay_shadow_migration_and_upgrade_end_no_check_and_write_no_record`
  - `test_retention_keeps_the_end_records_facts_and_prunes_the_others`
  - `test_the_rule_codes_the_classes_read_are_the_writers_own`
  - `test_the_screen_gates_and_withdrawal_reasons_have_their_classes`
  - `test_the_serving_build_records_its_after_close_decision_at_the_instant_that_read_used`
  - `test_the_stage_records_read_only_sql_counts_ends_and_unknowns_as_written`
  - `test_the_worker_records_the_deciding_branch_and_the_later_branches_that_also_held`
  - `test_why_item_shows_the_records_by_subject`
  - `test_writing_a_record_draws_no_id_from_the_decisions_stream`
- [tests/test_check_end_screen_records.py](../../../../../../tests/test_check_end_screen_records.py) — direct import
  - `test_a_refusal_after_a_pass_on_other_inputs_cannot_tell_the_lesson_from_them`
  - `test_a_screen_at_serve_records_its_turns_and_the_same_inputs_as_its_last_pass`
  - `test_a_screen_at_the_close_records_its_gate_and_its_inputs_from_the_close`
  - `test_fingerprints_compare_only_at_one_version_with_both_present`
- [tests/test_lesson_reply_report.py](../../../../../../tests/test_lesson_reply_report.py) — direct import
  - `test_an_answer_between_the_decision_and_the_ends_write_was_answered_first`
  - `test_recorded_evidence_classes_are_each_shown_and_unknown_ends_say_why`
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
