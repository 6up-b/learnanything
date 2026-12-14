---
title: "learnloop.attempts.delayed_check_exposure"
type: "module-reference"
status: "current"
refactor_status: "ACTIVE"
version: "1.0.0"
source_path: "src/learnloop/attempts/delayed_check_exposure.py"
source_paths:
  - "src/learnloop/attempts/delayed_check_exposure.py"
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
  - "learnloop.attempts.delayed_check_exposure module"
  - "src/learnloop/attempts/delayed_check_exposure.py"
tags:
  - "docs/module"
  - "architecture/reference"
  - "refactor/active"
  - "layer/domain"
  - "package/learnloop-attempts"
---

# `learnloop.attempts.delayed_check_exposure`

> [!info] Generated source reference
> Facts in this note are generated from the Python AST and repository tests, at the commit in [[Reference/_generated|Generated Reference Provenance]]. Purpose and change guidance are conservative inferences from those facts. Regenerate with `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_generate.py`; do not hand-edit generated sections.

Up: [[Reference/Modules/learnloop/attempts/_package|learnloop.attempts]] · Root: [[Module Catalog]] · Jump to [[#Public API|API]], [[#Who imports or calls it|callers]], [[#Tests that define behavior|tests]], or [[#Modification guidance|change guidance]].

## Why this module exists

`learnloop.attempts.delayed_check_exposure` exists within [[Reference/Modules/learnloop/attempts/_package|learnloop.attempts]] to own the behavior summarized by its module contract: Whether a lesson's generated delayed check can still be taken cold.

The authoritative system-level explanation remains in [[Learning System]]; this note records where this source module participates rather than restating those concepts.

^module-purpose

## Source facts

| Fact | Value |
|---|---|
| Source | [src/learnloop/attempts/delayed_check_exposure.py](../../../../../../src/learnloop/attempts/delayed_check_exposure.py) |
| Source lines | 611 |
| Owning package | [[Reference/Modules/learnloop/attempts/_package|learnloop.attempts]] |
| Architecture layer | `domain` |
| Refactor status | `ACTIVE` |

## Public API

- `topic_exposure(repository: Any, *, item_id: str, learning_object_id: str, lesson_id: str, since: str, now: str, submission: tuple[str | None, str | None] | None=None, knowledge: Any=None, observed: dict[str, Any] | None=None) -> str | None` ([source](../../../../../../src/learnloop/attempts/delayed_check_exposure.py), line 26) — Why the check can no longer be taken cold at ``now`` (its topic shown since ``since``), or None.
- `answer_exposure(repository: Any, item_id: str, *, at: str, submission: tuple[str | None, str | None] | None=None, knowledge: Any=None) -> dict[str, Any] | None` ([source](../../../../../../src/learnloop/attempts/delayed_check_exposure.py), line 215) — An answer to a ready generated delayed check, at ``at``: the check and why the answer is not cold, or None (not such a check, or cold).
- `answer_provenance(repository: Any, item_id: str, *, at: str, submission: tuple[str | None, str | None] | None=None, knowledge: Any=None) -> dict[str, Any] | None` ([source](../../../../../../src/learnloop/attempts/delayed_check_exposure.py), line 252) — :func:`answer_exposure`'s question with its provenance, for the record of a cold submission: the ready generated check on the item (None when there is none), whether its topic counts as shown at ``at`` (``why``: the same rule, the same reads, the same precedence), and what the r…
- `class Branch` ([source](../../../../../../src/learnloop/attempts/delayed_check_exposure.py), line 330) — One branch of the exposure rule as read: whether it holds, what it counted (reveal rows, or for re-teaching another lesson's checks) and, for the topic sum, its total.
- `class ExposureReading` ([source](../../../../../../src/learnloop/attempts/delayed_check_exposure.py), line 340) — Every branch of :func:`topic_exposure`'s rule read at once, each with what it counted, in the rule's order: a row on the check's own item; the topic's rows summed against the threshold (the committing lesson's own displays left out while it was open); after the lesson's close, t…
  - `reason(self) -> str | None` (line 357; public) — The rule's answer: the first branch that holds (``topic_exposure``'s reason on the same reads).
  - `holding(self) -> tuple[str, ...]` (line 365; public)
- `exposure_reading(repository: Any, *, item_id: str, learning_object_id: str, lesson_id: str, since: str, now: str, submission: tuple[str | None, str | None] | None=None, knowledge: Any=None, leave_out: frozenset[str]=frozenset(), leave_out_checks: frozenset[str]=frozenset()) -> ExposureReading` ([source](../../../../../../src/learnloop/attempts/delayed_check_exposure.py), line 370) — :func:`topic_exposure`'s rule as an :class:`ExposureReading`, reading only (it writes nothing and never reads the check's recorded events).
- `answer_lesson_priming(repository: Any, item_id: str, *, at: str, submission: tuple[str | None, str | None] | None=None, knowledge: Any=None) -> Any` ([source](../../../../../../src/learnloop/attempts/delayed_check_exposure.py), line 450) — For an answer whose own reads found its generated check exposed at ``at`` (the instant the decision read): whether lesson replies the learner had not opened then decided that, as a ``lesson_priming.PrimingFact``; None when the reading finds no exposure.
- `record_answer_exposure(repository: Any, exposure: dict[str, Any], *, attempt_id: str, algorithm_version: str, clock: Clock | None=None) -> bool` ([source](../../../../../../src/learnloop/attempts/delayed_check_exposure.py), line 533) — The exposure an answer found, on the check's ledger with the attempt (``exposed``, at most once).
- `for_live_answer(vault: Any, repository: Any, attempt: Any, *, clock: Clock | None=None, observed: dict[str, Any] | None=None) -> dict[str, Any] | None` ([source](../../../../../../src/learnloop/attempts/delayed_check_exposure.py), line 547) — ``apply_attempt``'s question for a live answer (its ``ApplyAttemptInput``): :func:`answer_exposure` at the vault's tag from mvp-0.80; None on replay, which reads the recorded attempt (``primed``) instead.
- `primed_if_exposed(vault: Any, repository: Any, attempt: Any, *, clock: Clock | None=None, observed: dict[str, Any] | None=None) -> tuple[Any, dict[str, Any] | None]` ([source](../../../../../../src/learnloop/attempts/delayed_check_exposure.py), line 567) — The attempt to apply (recorded ``primed`` when its check was exposed since its commitment) and the exposure found (:func:`for_live_answer`), for :func:`record` once the attempt is written.
- `primed_and_recorded(vault: Any, repository: Any, attempt: Any, *, clock: Clock | None=None) -> tuple[Any, dict[str, Any] | None]` ([source](../../../../../../src/learnloop/attempts/delayed_check_exposure.py), line 579) — :func:`primed_if_exposed`, and where that exposure primed an answer the learner did not prime themselves, whether lesson replies the learner had not opened decided it (on the draft's ``lesson_reply_record``), evaluated at the instant the exposure was read and in the same transac…
- `record(vault: Any, repository: Any, exposure: dict[str, Any], attempt_id: str, *, clock: Clock | None=None) -> bool` ([source](../../../../../../src/learnloop/attempts/delayed_check_exposure.py), line 604)

### Module constants

- `ANSWER_SHOWN_SINCE` ([src/learnloop/attempts/delayed_check_exposure.py](../../../../../../src/learnloop/attempts/delayed_check_exposure.py), line 22)
- `RETAUGHT_SINCE` ([src/learnloop/attempts/delayed_check_exposure.py](../../../../../../src/learnloop/attempts/delayed_check_exposure.py), line 23)
- `READ_LATER` ([src/learnloop/attempts/delayed_check_exposure.py](../../../../../../src/learnloop/attempts/delayed_check_exposure.py), line 140)

### Explicit exports

`__all__` declares:

- `ANSWER_SHOWN_SINCE`
- `RETAUGHT_SINCE`
- `Branch`
- `ExposureReading`
- `answer_exposure`
- `READ_LATER`
- `answer_lesson_priming`
- `answer_provenance`
- `exposure_reading`
- `for_live_answer`
- `primed_and_recorded`
- `primed_if_exposed`
- `record`
- `record_answer_exposure`
- `topic_exposure`

## Internal implementation anchors

- `_read_later(observed: dict[str, Any], *, read_topic: Any, read_after_close: Any, after_close: bool, retaught: Any, repository: Any) -> None` ([source](../../../../../../src/learnloop/attempts/delayed_check_exposure.py), line 143) — The branches after the deciding one, read the way the rule reads them, at the decision's instant, into ``observed["later"]``: whether each held and what it counted (a record keeps ids up to its cap and their count).
- `_note_branch(observed: dict[str, Any] | None, name: str, holds: bool, rows: Any, *, total: float | None=None, verdicts: Any=(), into: str='branches') -> None` ([source](../../../../../../src/learnloop/attempts/delayed_check_exposure.py), line 178) — One branch as the decision read it: whether it held, and each counted row's id and kind (the kinds name its cause for the record without a second read).
- `_note_retaught(observed: dict[str, Any], connection: Any, *, learning_object_id: str, lesson_id: str, since: str, now: str, into: str='branches') -> None` ([source](../../../../../../src/learnloop/attempts/delayed_check_exposure.py), line 196) — The re-teaching branch for the record: the other lessons' checks it found, at most as many as a record keeps, and how many there were (the decision itself reads only whether one exists).
- `_verdicts_applied(repository: Any, *, item_id: str, learning_object_id: str, since: str, until: str, counted: tuple[str, ...], knowledge: Any) -> tuple[str, ...]` ([source](../../../../../../src/learnloop/attempts/delayed_check_exposure.py), line 437) — The verdicts the after-close read applied: those it counted (a verdict standing in for its display) and every other admitted verdict on a display in its window, as the ledger reads report theirs.
- `_checks(connection: Any, check_ids: Any) -> list[tuple[str, str, str]]` ([source](../../../../../../src/learnloop/attempts/delayed_check_exposure.py), line 521) — ``(id, lesson_id, created_at)`` of the lesson checks named.

## Who imports or calls it

> [!note] Static evidence boundary
> “Calls” below means a direct call through a statically imported name that the AST can resolve. Registry, entry-point, reflection, and string-based dispatch can add runtime consumers.

- [[Reference/Modules/learnloop/attempts/attempts|learnloop.attempts.attempts]] — imports `module`; statically calls `primed_and_recorded`, `record`
- [[Reference/Modules/learnloop/attempts/cold_outcomes|learnloop.attempts.cold_outcomes]] — imports `answer_provenance`; statically calls `answer_provenance`
- [[Reference/Modules/learnloop/scheduling/lesson_delayed|learnloop.scheduling.lesson_delayed]] — imports `READ_LATER`, `topic_exposure`; statically calls `topic_exposure`

## Dependencies

### LearnLoop dependencies

- [[Reference/Modules/learnloop/algorithm_versions|learnloop.algorithm_versions]] — imports `delayed_generated_on`; calls `delayed_generated_on`
- [[Reference/Modules/learnloop/attempts/lesson_priming|learnloop.attempts.lesson_priming]] — imports `module`; calls `PrimingFact`, `evaluate_quietly`, `lessons_in`, `unopened_rows`, `with_delayed`
- [[Reference/Modules/learnloop/attempts/reveal_decisions|learnloop.attempts.reveal_decisions]] — imports `decision_knowledge`; calls `decision_knowledge`
- [[Reference/Modules/learnloop/attempts/reveal_ledger|learnloop.attempts.reveal_ledger]] — imports `production_admissibility`, `production_reveal_ids`, `production_reveal_rows`; calls `production_admissibility`, `production_reveal_ids`, `production_reveal_rows`
- [[Reference/Modules/learnloop/clock|learnloop.clock]] — imports `Clock`, `utc_now_iso`; calls `utc_now_iso`
- [[Reference/Modules/learnloop/db/lesson_replies|learnloop.db.lesson_replies]] — imports `module`; calls `lesson_of`, `opening`
- [[Reference/Modules/learnloop/db/stores/lessons|learnloop.db.stores.lessons]] — imports `module`; calls `delayed_events`, `insert_delayed_event`
- [[Reference/Modules/learnloop/provenance|learnloop.provenance]] — imports `module`
- [[Reference/Modules/learnloop/serve_eligibility|learnloop.serve_eligibility]] — imports `AUTO_PRIME_REVEAL_THRESHOLD`, `disclosure_identity`, `is_own_disclosure`, `read_answer_shown`, `repository_knowledge`, `verdict_rows`; calls `disclosure_identity`, `is_own_disclosure`, `read_answer_shown`, `repository_knowledge`, `verdict_rows`

### Platform and third-party dependencies

- Standard library: `__future__`, `dataclasses`, `typing`
- Third party: none imported directly

## Larger workflow participation

Use this module in context through:

- [[Process Model Output]]
- [[Inspect Persistent State]]

Static participation evidence comes from [[Reference/Modules/learnloop/attempts/attempts|learnloop.attempts.attempts]], [[Reference/Modules/learnloop/attempts/cold_outcomes|learnloop.attempts.cold_outcomes]], [[Reference/Modules/learnloop/scheduling/lesson_delayed|learnloop.scheduling.lesson_delayed]].

The workflow notes own end-to-end sequencing; this reference owns only the module-level source map, contracts, and change surface.

## Tests that define behavior

- [tests/lesson_replies_helpers.py](../../../../../../tests/lesson_replies_helpers.py) — direct import
- [tests/test_check_end_records.py](../../../../../../tests/test_check_end_records.py) — direct import
  - `test_a_door_records_the_cause_it_never_stored_before`
  - `test_a_later_branch_whose_read_fails_leaves_decided_alone_unknown_and_the_end_standing`
  - `test_rebuild_replay_shadow_migration_and_upgrade_end_no_check_and_write_no_record`
  - `test_the_decision_with_its_evidence_is_the_decision_without_it_on_every_fixture`
  - `test_the_rule_codes_the_classes_read_are_the_writers_own`
  - `test_the_serving_build_records_its_after_close_decision_at_the_instant_that_read_used`
  - `test_the_stage_records_read_only_sql_counts_ends_and_unknowns_as_written`
  - `test_the_worker_records_the_deciding_branch_and_the_later_branches_that_also_held`
- [tests/test_lesson_reply_priming.py](../../../../../../tests/test_lesson_reply_priming.py) — direct import
  - `test_a_failed_after_close_read_records_unknown_never_decided`
  - `test_an_exempt_display_of_a_lesson_without_intervals_is_no_reason_for_unknown`
  - `test_another_lessons_unopened_check_on_the_topic_decides_a_retaught_exposure`
  - `test_answer_provenance_is_unchanged_for_every_existing_caller`
  - `test_the_committing_lessons_display_on_the_checks_own_item_counts_and_its_topic_displays_do_not`
  - `test_the_delayed_record_reads_at_the_instant_the_decision_read`
  - `test_the_reading_leaves_out_the_rows_it_is_given_and_lists_every_holding_branch`
  - `test_the_readings_first_holding_branch_equals_topic_exposures_reason`
  - `test_the_readings_verdicts_include_the_after_close_branchs`
- [tests/test_lesson_reply_report.py](../../../../../../tests/test_lesson_reply_report.py) — direct import
  - `test_an_answer_between_the_decision_and_the_ends_write_was_answered_first`
  - `test_recorded_evidence_classes_are_each_shown_and_unknown_ends_say_why`
- [tests/test_lesson_steps_ls6a_edges.py](../../../../../../tests/test_lesson_steps_ls6a_edges.py) — direct import
  - `test_a_terminal_exposure_keeps_its_event_and_the_rows_that_caused_it`
  - `test_another_lessons_check_on_the_learning_object_is_the_re_teaching_it_names`
- [tests/test_reveal_read_identity.py](../../../../../../tests/test_reveal_read_identity.py) — direct import
- [tests/test_reveal_verdict_knowledge.py](../../../../../../tests/test_reveal_verdict_knowledge.py) — direct import
  - `test_a_verdict_arriving_while_a_delayed_check_answer_is_graded_does_not_prime_it`
- [tests/test_teacher_te8a_serve_screen.py](../../../../../../tests/test_teacher_te8a_serve_screen.py) — direct import
  - `test_a_question_whose_premise_gives_a_published_checks_answer_left_unanswered_makes_it_not_cold`
  - `test_feedback_after_a_generated_check_is_published_makes_its_answer_not_cold`

## Modification guidance

- Change delayed check exposure policy here when attempts owns the invariant; expose cross-domain use through public names and avoid new private or function-local dependency edges.
- Run the directly importing tests below, then the architecture/import-linter checks when imports or public ownership change.
- Treat `__all__` as an intentional compatibility surface and update consumers and documentation when it changes.

### Regeneration and review checklist

1. Modify [src/learnloop/attempts/delayed_check_exposure.py](../../../../../../src/learnloop/attempts/delayed_check_exposure.py) and its owning tests.
2. Regenerate [[Module Catalog]] so imports, symbols, source provenance, and test anchors remain current.
3. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_validate.py`.
4. If ownership or workflow behavior changed, update the linked canonical concept or workflow note—not a duplicate explanation here.
