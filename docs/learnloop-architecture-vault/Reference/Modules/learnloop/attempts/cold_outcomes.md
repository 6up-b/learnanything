---
title: "learnloop.attempts.cold_outcomes"
type: "module-reference"
status: "current"
refactor_status: "ACTIVE"
version: "1.0.0"
source_path: "src/learnloop/attempts/cold_outcomes.py"
source_paths:
  - "src/learnloop/attempts/cold_outcomes.py"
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
  - "learnloop.attempts.cold_outcomes module"
  - "src/learnloop/attempts/cold_outcomes.py"
tags:
  - "docs/module"
  - "architecture/reference"
  - "refactor/active"
  - "layer/domain"
  - "package/learnloop-attempts"
---

# `learnloop.attempts.cold_outcomes`

> [!info] Generated source reference
> Facts in this note are generated from the Python AST and repository tests, at the commit in [[Reference/_generated|Generated Reference Provenance]]. Purpose and change guidance are conservative inferences from those facts. Regenerate with `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_generate.py`; do not hand-edit generated sections.

Up: [[Reference/Modules/learnloop/attempts/_package|learnloop.attempts]] · Root: [[Module Catalog]] · Jump to [[#Public API|API]], [[#Who imports or calls it|callers]], [[#Tests that define behavior|tests]], or [[#Modification guidance|change guidance]].

## Why this module exists

`learnloop.attempts.cold_outcomes` exists within [[Reference/Modules/learnloop/attempts/_package|learnloop.attempts]] to own the behavior summarized by its module contract: What became of each cold submission: the record a grading door keeps of a measurement it was sent for.

The authoritative system-level explanation remains in [[Learning System]]; this note records where this source module participates rather than restating those concepts.

^module-purpose

## Source facts

| Fact | Value |
|---|---|
| Source | [src/learnloop/attempts/cold_outcomes.py](../../../../../../src/learnloop/attempts/cold_outcomes.py) |
| Source lines | 355 |
| Owning package | [[Reference/Modules/learnloop/attempts/_package|learnloop.attempts]] |
| Architecture layer | `domain` |
| Refactor status | `ACTIVE` |

## Public API

- `track(repository: Any) -> Iterator[None]` ([source](../../../../../../src/learnloop/attempts/cold_outcomes.py), line 91) — Around a grading door: its decision before grading records the admission (:func:`at_door`), its application's decision is remembered (:func:`at_application`), and a refusal at application leaving the door is recorded as the admission's disposition, in a new short transaction, on…
- `tracked(door: Callable[..., Any]) -> Callable[..., Any]` ([source](../../../../../../src/learnloop/attempts/cold_outcomes.py), line 114) — A grading door ``door(vault, repository, ...)`` run inside :func:`track`.
- `measurement_key(repository: Any, inputs: serve_eligibility.EligibilityInputs, decision: serve_eligibility.EligibilityDecision) -> str | None` ([source](../../../../../../src/learnloop/attempts/cold_outcomes.py), line 125) — The cold measurement a submit decision names, or None: the due cold follow-up task it answers (or refuses for), else a ready generated delayed check on the item.
- `at_door(repository: Any, draft: Any, inputs: serve_eligibility.EligibilityInputs, decision: serve_eligibility.EligibilityDecision, *, clock: Clock | None=None) -> None` ([source](../../../../../../src/learnloop/attempts/cold_outcomes.py), line 151) — The door's decision before grading, for a tracked door: its admission row when the submission is a cold one.
- `at_application(repository: Any, inputs: serve_eligibility.EligibilityInputs, decision: serve_eligibility.EligibilityDecision) -> _Application | None` ([source](../../../../../../src/learnloop/attempts/cold_outcomes.py), line 185) — A decision taken after the admission (the graded door's own check before it applies, the application in its transaction, a fallback door of the same submission): the reveal rows it counted that the admission had not seen, and whether the decision on the seen rows alone would hav…
- `admitted() -> bool` ([source](../../../../../../src/learnloop/attempts/cold_outcomes.py), line 217) — Whether the tracked submission's admission is written: every later decision of it (the graded door's own check before it applies, the application, a fallback door) is a decision after admission.
- `late_refusal_words(application: _Application | None) -> str | None` ([source](../../../../../../src/learnloop/attempts/cold_outcomes.py), line 225) — The words for a refusal at application: a lesson's display committed while the answer was graded, and the decision on what the admission had seen would have admitted it.
- `record_applied(repository: Any, attempt_id: str, *, delayed_exposed: bool=False, clock: Clock | None=None) -> None` ([source](../../../../../../src/learnloop/attempts/cold_outcomes.py), line 234) — Inside the attempt's own transaction: its admission's disposition, ``attempt_recorded``.
- `report(repository: Any) -> dict[str, Any]` ([source](../../../../../../src/learnloop/attempts/cold_outcomes.py), line 260) — The counters, per month of admission (read-only).

### Module constants

- `ADMISSIONS` ([src/learnloop/attempts/cold_outcomes.py](../../../../../../src/learnloop/attempts/cold_outcomes.py), line 47)
- `DISPOSITIONS` ([src/learnloop/attempts/cold_outcomes.py](../../../../../../src/learnloop/attempts/cold_outcomes.py), line 48)
- `ADMITTED` ([src/learnloop/attempts/cold_outcomes.py](../../../../../../src/learnloop/attempts/cold_outcomes.py), line 49)
- `REFUSED_BEFORE_GRADING` ([src/learnloop/attempts/cold_outcomes.py](../../../../../../src/learnloop/attempts/cold_outcomes.py), line 50)
- `ATTEMPT_RECORDED` ([src/learnloop/attempts/cold_outcomes.py](../../../../../../src/learnloop/attempts/cold_outcomes.py), line 51)
- `REFUSED_AT_APPLICATION` ([src/learnloop/attempts/cold_outcomes.py](../../../../../../src/learnloop/attempts/cold_outcomes.py), line 52)
- `LATE_LESSON_REFUSAL` ([src/learnloop/attempts/cold_outcomes.py](../../../../../../src/learnloop/attempts/cold_outcomes.py), line 55)
- `_ACTIVE` ([src/learnloop/attempts/cold_outcomes.py](../../../../../../src/learnloop/attempts/cold_outcomes.py), line 87)

### Explicit exports

`__all__` declares:

- `ADMISSIONS`
- `ADMITTED`
- `ATTEMPT_RECORDED`
- `DISPOSITIONS`
- `LATE_LESSON_REFUSAL`
- `REFUSED_AT_APPLICATION`
- `REFUSED_BEFORE_GRADING`
- `admitted`
- `at_application`
- `at_door`
- `late_refusal_words`
- `measurement_key`
- `record_applied`
- `report`
- `track`
- `tracked`

## Internal implementation anchors

- `class _Admission` ([source](../../../../../../src/learnloop/attempts/cold_outcomes.py), line 60)
- `class _Application` ([source](../../../../../../src/learnloop/attempts/cold_outcomes.py), line 72)
- `class _Tracker` ([source](../../../../../../src/learnloop/attempts/cold_outcomes.py), line 80)
- `_ready_delayed_check(repository: Any, item_id: str) -> tuple[str, str, str] | None` ([source](../../../../../../src/learnloop/attempts/cold_outcomes.py), line 137)
- `_write_disposition(repository: Any, admission_id: str, disposition: str, *, attempt_id: str | None, refusal: str | None, application: _Application, clock: Clock | None) -> None` ([source](../../../../../../src/learnloop/attempts/cold_outcomes.py), line 249)
- `_reveal_bases(connection: Any, ids: set[str]) -> Mapping[str, str]` ([source](../../../../../../src/learnloop/attempts/cold_outcomes.py), line 320)
- `_lessons_of(ids: list[str], bases: Mapping[str, str]) -> set[str]` ([source](../../../../../../src/learnloop/attempts/cold_outcomes.py), line 333)
- `_answered_cold(connection: Any, key: str, item_id: str, attempt_id: str | None) -> bool` ([source](../../../../../../src/learnloop/attempts/cold_outcomes.py), line 337) — Whether the recorded attempt answered its measurement cold, as that measurement's own ledger says: the cold task consumed by it, or the delayed check answered by it with no exposure recorded.

## Who imports or calls it

> [!note] Static evidence boundary
> “Calls” below means a direct call through a statically imported name that the AST can resolve. Registry, entry-point, reflection, and string-based dispatch can add runtime consumers.

- [[Reference/Modules/learnloop/attempts/attempts|learnloop.attempts.attempts]] — imports `module`; statically calls `admitted`, `at_application`, `at_door`, `late_refusal_words`, `record_applied`
- [[Reference/Modules/learnloop/teacher/report|learnloop.teacher.report]] — imports `module`; statically calls `report`

## Dependencies

### LearnLoop dependencies

- [[Reference/Modules/learnloop/attempts/delayed_check_exposure|learnloop.attempts.delayed_check_exposure]] — imports `answer_exposure`; calls `answer_exposure`
- [[Reference/Modules/learnloop/attempts/reveal_decisions|learnloop.attempts.reveal_decisions]] — imports `decision_knowledge`; calls `decision_knowledge`
- [[Reference/Modules/learnloop/clock|learnloop.clock]] — imports `Clock`, `utc_now_iso`; calls `utc_now_iso`
- [[Reference/Modules/learnloop/db/stores/cold_submissions|learnloop.db.stores.cold_submissions]] — imports `module`; calls `insert_admission`, `insert_disposition`
- [[Reference/Modules/learnloop/db/stores/lessons|learnloop.db.stores.lessons]] — imports `module`; calls `delayed_events`
- [[Reference/Modules/learnloop/ids|learnloop.ids]] — imports `new_ulid`; calls `new_ulid`
- [[Reference/Modules/learnloop/serve_eligibility|learnloop.serve_eligibility]] — imports `module`; calls `active_task`, `decide`, `submit_exposure`, `trace_hash`

### Platform and third-party dependencies

- Standard library: `__future__`, `collections`, `contextlib`, `contextvars`, `dataclasses`, `functools`, `json`, `typing`
- Third party: none imported directly

## Larger workflow participation

Use this module in context through:

- [[Process Model Output]]
- [[Inspect Persistent State]]

Static participation evidence comes from [[Reference/Modules/learnloop/attempts/attempts|learnloop.attempts.attempts]], [[Reference/Modules/learnloop/teacher/report|learnloop.teacher.report]].

The workflow notes own end-to-end sequencing; this reference owns only the module-level source map, contracts, and change surface.

## Tests that define behavior

- [tests/test_lesson_steps_ls6a_measurement.py](../../../../../../tests/test_lesson_steps_ls6a_measurement.py) — direct import
  - `test_a_cold_submission_is_admitted_before_grading_with_the_rows_its_decision_saw`
  - `test_a_lesson_display_committed_while_the_answer_is_graded_is_a_refusal_at_application_recorded_after_the_rollback`
  - `test_a_process_killed_between_admission_and_decision_leaves_an_unresolved_admission_a_resend_resolves`
  - `test_a_refusal_before_grading_writes_a_refused_admission_and_no_disposition`
  - `test_the_agent_doors_fallback_meets_the_same_refusal_and_writes_no_second_disposition`
  - `test_the_report_counts_each_disposition_over_admitted_cold_submissions`

## Modification guidance

- Change cold outcomes policy here when attempts owns the invariant; expose cross-domain use through public names and avoid new private or function-local dependency edges.
- Run the directly importing tests below, then the architecture/import-linter checks when imports or public ownership change.
- Treat `__all__` as an intentional compatibility surface and update consumers and documentation when it changes.

### Regeneration and review checklist

1. Modify [src/learnloop/attempts/cold_outcomes.py](../../../../../../src/learnloop/attempts/cold_outcomes.py) and its owning tests.
2. Regenerate [[Module Catalog]] so imports, symbols, source provenance, and test anchors remain current.
3. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_validate.py`.
4. If ownership or workflow behavior changed, update the linked canonical concept or workflow note—not a duplicate explanation here.
