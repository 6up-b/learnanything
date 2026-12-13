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

`learnloop.attempts.cold_outcomes` exists within [[Reference/Modules/learnloop/attempts/_package|learnloop.attempts]] to own the behavior summarized by its module contract: What became of each cold submission: the record a live grading door keeps of a measurement it was sent for.

The authoritative system-level explanation remains in [[Learning System]]; this note records where this source module participates rather than restating those concepts.

^module-purpose

## Source facts

| Fact | Value |
|---|---|
| Source | [src/learnloop/attempts/cold_outcomes.py](../../../../../../src/learnloop/attempts/cold_outcomes.py) |
| Source lines | 371 |
| Owning package | [[Reference/Modules/learnloop/attempts/_package|learnloop.attempts]] |
| Architecture layer | `domain` |
| Refactor status | `ACTIVE` |

## Public API

- `track(repository: Any) -> Iterator[None]` ([source](../../../../../../src/learnloop/attempts/cold_outcomes.py), line 113) — Around a live grading entry point: its first decision is latched (and admitted when cold), later decisions are compared with the admission, and a refusal leaving the entry point is recorded as the admission's disposition, in a new short transaction, then re-raised.
- `first_live_decision() -> bool` ([source](../../../../../../src/learnloop/attempts/cold_outcomes.py), line 139) — Whether the next submit decision is the first of a live grading entry point's submission (inside :func:`track`, none taken yet): where the submission's record is captured, once per invocation.
- `tracked(door: Callable[..., Any]) -> Callable[..., Any]` ([source](../../../../../../src/learnloop/attempts/cold_outcomes.py), line 147) — A live grading entry point ``door(vault, repository, ...)`` run inside :func:`track`.
- `measurement_key(repository: Any, inputs: serve_eligibility.EligibilityInputs, decision: serve_eligibility.EligibilityDecision) -> str | None` ([source](../../../../../../src/learnloop/attempts/cold_outcomes.py), line 158) — The cold measurement a submit decision names, or None: the due cold follow-up task it answers (or refuses for), else a ready generated delayed check on the item.
- `decide(repository: Any, draft: Any, inputs: serve_eligibility.EligibilityInputs, decision: serve_eligibility.EligibilityDecision, *, at_application: bool, clock: Clock | None=None) -> tuple[str | None, str]` ([source](../../../../../../src/learnloop/attempts/cold_outcomes.py), line 181) — A submit decision of the tracked submission, recorded: the first one (never the application's) writes the admission when the submission is cold; every later one is compared with it.
- `late_refusal_words(observation: _Observation | None) -> str | None` ([source](../../../../../../src/learnloop/attempts/cold_outcomes.py), line 283) — The words for a refusal after admission that exposure committed while the answer was being checked decided, when that exposure was a lesson's.
- `lesson_reply_words(repository: Any, inputs: serve_eligibility.EligibilityInputs, decision: serve_eligibility.EligibilityDecision, *, words: str | None, stage: str) -> str | None` ([source](../../../../../../src/learnloop/attempts/cold_outcomes.py), line 294) — The refusal's words, naming unopened lesson replies when they decided a refusal before grading at its first door (:data:`LESSON_REPLY_REFUSAL`).
- `resent() -> bool` ([source](../../../../../../src/learnloop/attempts/cold_outcomes.py), line 308) — Whether the tracked submission's door found its admission already written (the same words sent again): a refusal there keeps the door's own words, since what decided it may have come long after the first sending.
- `record_applied(repository: Any, attempt_id: str, *, delayed_exposed: bool=False, clock: Clock | None=None) -> None` ([source](../../../../../../src/learnloop/attempts/cold_outcomes.py), line 316) — Inside the attempt's own transaction: its admission's disposition, ``attempt_recorded``, with the overlap facts of the application's own decision.
- `lesson_names(connection: Any, reveal_ids: Iterable[str], check_ids: Iterable[str]) -> set[str]` ([source](../../../../../../src/learnloop/attempts/cold_outcomes.py), line 342) — The lessons provenance names: a reveal row of ``lesson:<id>``, and another lesson's check (its re-teaching).

### Module constants

- `LOG` ([src/learnloop/attempts/cold_outcomes.py](../../../../../../src/learnloop/attempts/cold_outcomes.py), line 53)
- `ADMISSIONS` ([src/learnloop/attempts/cold_outcomes.py](../../../../../../src/learnloop/attempts/cold_outcomes.py), line 55)
- `DISPOSITIONS` ([src/learnloop/attempts/cold_outcomes.py](../../../../../../src/learnloop/attempts/cold_outcomes.py), line 56)
- `ADMITTED` ([src/learnloop/attempts/cold_outcomes.py](../../../../../../src/learnloop/attempts/cold_outcomes.py), line 57)
- `REFUSED_BEFORE_GRADING` ([src/learnloop/attempts/cold_outcomes.py](../../../../../../src/learnloop/attempts/cold_outcomes.py), line 58)
- `ATTEMPT_RECORDED` ([src/learnloop/attempts/cold_outcomes.py](../../../../../../src/learnloop/attempts/cold_outcomes.py), line 59)
- `REFUSED_AT_APPLICATION` ([src/learnloop/attempts/cold_outcomes.py](../../../../../../src/learnloop/attempts/cold_outcomes.py), line 60)
- `REFUSED_ON_RESEND` ([src/learnloop/attempts/cold_outcomes.py](../../../../../../src/learnloop/attempts/cold_outcomes.py), line 61)
- `LESSON_REPLY_REFUSAL` ([src/learnloop/attempts/cold_outcomes.py](../../../../../../src/learnloop/attempts/cold_outcomes.py), line 65)
- `LATE_LESSON_REFUSAL` ([src/learnloop/attempts/cold_outcomes.py](../../../../../../src/learnloop/attempts/cold_outcomes.py), line 68)
- `_ACTIVE` ([src/learnloop/attempts/cold_outcomes.py](../../../../../../src/learnloop/attempts/cold_outcomes.py), line 109)

### Explicit exports

`__all__` declares:

- `ADMISSIONS`
- `ADMITTED`
- `ATTEMPT_RECORDED`
- `DISPOSITIONS`
- `LATE_LESSON_REFUSAL`
- `LESSON_REPLY_REFUSAL`
- `lesson_reply_words`
- `REFUSED_AT_APPLICATION`
- `REFUSED_BEFORE_GRADING`
- `REFUSED_ON_RESEND`
- `decide`
- `late_refusal_words`
- `lesson_names`
- `first_live_decision`
- `measurement_key`
- `record_applied`
- `resent`
- `track`
- `tracked`

## Internal implementation anchors

- `class _Admission` ([source](../../../../../../src/learnloop/attempts/cold_outcomes.py), line 73)
- `class _Observation` ([source](../../../../../../src/learnloop/attempts/cold_outcomes.py), line 87)
- `class _Tracker` ([source](../../../../../../src/learnloop/attempts/cold_outcomes.py), line 97)
- `_ready_delayed_check(repository: Any, item_id: str) -> tuple[str, str, str] | None` ([source](../../../../../../src/learnloop/attempts/cold_outcomes.py), line 170)
- `_admit(tracker: _Tracker, repository: Any, draft: Any, inputs: serve_eligibility.EligibilityInputs, decision: serve_eligibility.EligibilityDecision, clock: Clock | None) -> None` ([source](../../../../../../src/learnloop/attempts/cold_outcomes.py), line 205)
- `_observe(tracker: _Tracker, repository: Any, draft: Any, inputs: serve_eligibility.EligibilityInputs, decision: serve_eligibility.EligibilityDecision, *, disposition: str) -> _Observation` ([source](../../../../../../src/learnloop/attempts/cold_outcomes.py), line 245)
- `_write_disposition(repository: Any, admission_id: str, disposition: str, *, attempt_id: str | None, observation: _Observation, clock: Clock | None) -> None` ([source](../../../../../../src/learnloop/attempts/cold_outcomes.py), line 332)
- `_reveal_bases(connection: Any, ids: set[str]) -> Mapping[str, str]` ([source](../../../../../../src/learnloop/attempts/cold_outcomes.py), line 355)

## Who imports or calls it

> [!note] Static evidence boundary
> “Calls” below means a direct call through a statically imported name that the AST can resolve. Registry, entry-point, reflection, and string-based dispatch can add runtime consumers.

- [[Reference/Modules/learnloop/attempts/attempts|learnloop.attempts.attempts]] — imports `module`; statically calls `decide`, `first_live_decision`, `measurement_key`, `record_applied`
- [[Reference/Modules/learnloop/teacher/cold_report|learnloop.teacher.cold_report]] — imports `module`; statically calls `lesson_names`
- [[Reference/Modules/learnloop/tui/screens/practice|learnloop.tui.screens.practice]] — imports `module`; statically calls `track`
- [[Reference/Modules/learnloop_sidecar/handlers/practice|learnloop_sidecar.handlers.practice]] — imports `module`; statically calls `track`

## Dependencies

### LearnLoop dependencies

- [[Reference/Modules/learnloop/attempts/delayed_check_exposure|learnloop.attempts.delayed_check_exposure]] — imports `answer_provenance`; calls `answer_provenance`
- [[Reference/Modules/learnloop/attempts/lesson_priming|learnloop.attempts.lesson_priming]] — imports `refusal_decided`; calls `refusal_decided`
- [[Reference/Modules/learnloop/attempts/reveal_decisions|learnloop.attempts.reveal_decisions]] — imports `decision_knowledge`; calls `decision_knowledge`
- [[Reference/Modules/learnloop/clock|learnloop.clock]] — imports `Clock`, `utc_now_iso`; calls `utc_now_iso`
- [[Reference/Modules/learnloop/db/stores/cold_submissions|learnloop.db.stores.cold_submissions]] — imports `module`; calls `has_disposition`, `insert_admission`, `insert_disposition`
- [[Reference/Modules/learnloop/db/stores/lessons|learnloop.db.stores.lessons]] — imports `module`; calls `delayed_events`
- [[Reference/Modules/learnloop/ids|learnloop.ids]] — imports `new_ulid`; calls `new_ulid`
- [[Reference/Modules/learnloop/serve_eligibility|learnloop.serve_eligibility]] — imports `module`; calls `active_task`, `decide`, `submit_exposure`, `trace_hash`

### Platform and third-party dependencies

- Standard library: `__future__`, `collections`, `contextlib`, `contextvars`, `dataclasses`, `functools`, `logging`, `typing`
- Third party: none imported directly

## Larger workflow participation

Use this module in context through:

- [[Process Model Output]]
- [[Inspect Persistent State]]

Static participation evidence comes from [[Reference/Modules/learnloop/attempts/attempts|learnloop.attempts.attempts]], [[Reference/Modules/learnloop/teacher/cold_report|learnloop.teacher.cold_report]], [[Reference/Modules/learnloop/tui/screens/practice|learnloop.tui.screens.practice]], [[Reference/Modules/learnloop_sidecar/handlers/practice|learnloop_sidecar.handlers.practice]].

The workflow notes own end-to-end sequencing; this reference owns only the module-level source map, contracts, and change surface.

## Tests that define behavior

- [tests/test_lesson_reply_priming.py](../../../../../../tests/test_lesson_reply_priming.py) — direct import
  - `test_a_refusal_before_grading_decided_by_unopened_replies_says_so_and_its_decision_record_is_unchanged`
- [tests/test_lesson_steps_ls6a_edges.py](../../../../../../tests/test_lesson_steps_ls6a_edges.py) — direct import
  - `test_a_disposition_that_cannot_be_written_never_replaces_the_refusal`
  - `test_a_resend_refused_at_its_door_resolves_the_admitted_submission`
  - `test_another_lessons_check_on_the_learning_object_is_the_re_teaching_it_names`
  - `test_exposure_after_the_fallbacks_successful_check_is_the_refusal_at_application`
- [tests/test_lesson_steps_ls6a_measurement.py](../../../../../../tests/test_lesson_steps_ls6a_measurement.py) — direct import
  - `test_a_cold_submission_is_admitted_before_grading_with_the_rows_its_decision_saw`
  - `test_a_lesson_display_committed_while_the_answer_is_graded_is_a_refusal_at_application_recorded_after_the_rollback`
  - `test_a_refusal_before_grading_writes_a_refused_admission_and_no_disposition`
  - `test_the_agent_doors_fallback_meets_the_same_refusal_and_writes_no_second_disposition`

## Modification guidance

- Change cold outcomes policy here when attempts owns the invariant; expose cross-domain use through public names and avoid new private or function-local dependency edges.
- Run the directly importing tests below, then the architecture/import-linter checks when imports or public ownership change.
- Treat `__all__` as an intentional compatibility surface and update consumers and documentation when it changes.

### Regeneration and review checklist

1. Modify [src/learnloop/attempts/cold_outcomes.py](../../../../../../src/learnloop/attempts/cold_outcomes.py) and its owning tests.
2. Regenerate [[Module Catalog]] so imports, symbols, source provenance, and test anchors remain current.
3. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_validate.py`.
4. If ownership or workflow behavior changed, update the linked canonical concept or workflow note—not a duplicate explanation here.
