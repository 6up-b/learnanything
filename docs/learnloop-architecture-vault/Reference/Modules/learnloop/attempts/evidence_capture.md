---
title: "learnloop.attempts.evidence_capture"
type: "module-reference"
status: "current"
refactor_status: "ACTIVE"
version: "1.0.0"
source_path: "src/learnloop/attempts/evidence_capture.py"
source_paths:
  - "src/learnloop/attempts/evidence_capture.py"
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
  - "learnloop.attempts.evidence_capture module"
  - "src/learnloop/attempts/evidence_capture.py"
tags:
  - "docs/module"
  - "architecture/reference"
  - "refactor/active"
  - "layer/domain"
  - "package/learnloop-attempts"
---

# `learnloop.attempts.evidence_capture`

> [!info] Generated source reference
> Facts in this note are generated from the Python AST and repository tests, at the commit in [[Reference/_generated|Generated Reference Provenance]]. Purpose and change guidance are conservative inferences from those facts. Regenerate with `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_generate.py`; do not hand-edit generated sections.

Up: [[Reference/Modules/learnloop/attempts/_package|learnloop.attempts]] · Root: [[Module Catalog]] · Jump to [[#Public API|API]], [[#Who imports or calls it|callers]], [[#Tests that define behavior|tests]], or [[#Modification guidance|change guidance]].

## Why this module exists

`learnloop.attempts.evidence_capture` exists within [[Reference/Modules/learnloop/attempts/_package|learnloop.attempts]] to own the behavior summarized by its module contract: The submission record: what a submission was when its evidence became final at the server, captured once, kept whole, and linked to the attempt (or causal report) applied from it.

The authoritative system-level explanation remains in [[Learning System]]; this note records where this source module participates rather than restating those concepts.

^module-purpose

## Source facts

| Fact | Value |
|---|---|
| Source | [src/learnloop/attempts/evidence_capture.py](../../../../../../src/learnloop/attempts/evidence_capture.py) |
| Source lines | 468 |
| Owning package | [[Reference/Modules/learnloop/attempts/_package|learnloop.attempts]] |
| Architecture layer | `domain` |
| Refactor status | `ACTIVE` |

## Public API

- `payload_version(source: str) -> str` ([source](../../../../../../src/learnloop/attempts/evidence_capture.py), line 86)
- `revision_hash(source: str, payload: Mapping[str, Any], binding: Mapping[str, Any]) -> str` ([source](../../../../../../src/learnloop/attempts/evidence_capture.py), line 90) — The revision's identity: SHA-256 over the payload's version and the canonical payload and binding.
- `at_practice_door(vault: Any, repository: Any, draft: Any, *, item: Any, learning_object_id: str | None, inputs: Any, decision: Any, measurement_key: Callable[[], str | None], clock: Clock | None=None) -> Any` ([source](../../../../../../src/learnloop/attempts/evidence_capture.py), line 250) — The record of a live door's submission at its first decision, before grading: ``draft`` with the record's id (unchanged otherwise), or ``draft`` itself when the capture was skipped.
- `at_self_grade_freeze(vault: Any, repository: Any, *, item: Any, session_id: str | None, submission_id: str, answer_md: str, explanation_md: str | None, clock: Clock | None=None) -> str | None` ([source](../../../../../../src/learnloop/attempts/evidence_capture.py), line 290) — The record of a plain self-grade's frozen trace, once the freeze is saved and before the key is shown.
- `at_exam_answer(vault: Any, repository: Any, *, session_id: str, practice_item_id: str, answer_md: str, clock: Clock | None=None) -> str | None` ([source](../../../../../../src/learnloop/attempts/evidence_capture.py), line 310) — The record of an exam answer, inside the transaction that stored it (a savepoint): keyed by the answer's persisted id, read back here because the store returns none and keeps an existing row.
- `staged_exam_record(repository: Any, answer_id: str) -> str | None` ([source](../../../../../../src/learnloop/attempts/evidence_capture.py), line 330) — The record an exam answer's Next captured, for its attempt at Finish; None for an answer staged before records existed or whose capture was skipped (its attempt is then read ``legacy``).
- `at_teach_back_close(vault: Any, repository: Any, *, item: Any, conversation_id: str | None, transcript_md: str, asked_criterion_ids: Sequence[str], session_id: str | None, clock: Clock | None=None) -> str | None` ([source](../../../../../../src/learnloop/attempts/evidence_capture.py), line 343) — The record of a teach-back's close, once its transcript is rendered and before grading: keyed by the conversation; a close with no conversation id is its own identity, as its paid-result recovery treats it.
- `at_lesson_check(vault: Any, repository: Any, *, lesson_id: str, check_ref: str, item: Any, answer: str, clock: Clock | None=None) -> str | None` ([source](../../../../../../src/learnloop/attempts/evidence_capture.py), line 362) — The record of a lesson check's answer at its acceptance, before grading.
- `at_lesson_probe(vault: Any, repository: Any, *, lesson_id: str, probe_id: str, attempt_id: str, item: Any, answer: str, clock: Clock | None=None) -> str | None` ([source](../../../../../../src/learnloop/attempts/evidence_capture.py), line 376) — The record of a lesson probe's answer at its acceptance, before grading.
- `at_eliciting_response(vault: Any, repository: Any, *, report_id: str, attempt: Mapping[str, Any], factor_id: str, response_md: str, suggestion_index: Any, suggestion_id: str | None, clock: Clock | None=None) -> str | None` ([source](../../../../../../src/learnloop/attempts/evidence_capture.py), line 389) — The record of an eliciting repair's answer and its link to the causal report, inside the report's own transaction (each a savepoint of it).
- `historical_writer() -> Iterator[None]` ([source](../../../../../../src/learnloop/attempts/evidence_capture.py), line 416) — Attempts applied in this context are a historical writer's (an import, seeding, a self-report, a calibration, a simulation): each is captured at its application as ``historical``.
- `historical(writer: Callable[..., Any]) -> Callable[..., Any]` ([source](../../../../../../src/learnloop/attempts/evidence_capture.py), line 427) — A historical writer's function, run inside :func:`historical_writer`.
- `link_application(vault: Any, repository: Any, attempt: Any, attempt_id: str, *, clock: Clock | None=None) -> None` ([source](../../../../../../src/learnloop/attempts/evidence_capture.py), line 438) — Inside a new attempt's application transaction: the link to the record its draft carries, or, for a historical writer's attempt, its capture at application and that link.

### Module constants

- `LOG` ([src/learnloop/attempts/evidence_capture.py](../../../../../../src/learnloop/attempts/evidence_capture.py), line 40)
- `CAPTURE_VERSION` ([src/learnloop/attempts/evidence_capture.py](../../../../../../src/learnloop/attempts/evidence_capture.py), line 44)
- `LEGACY` ([src/learnloop/attempts/evidence_capture.py](../../../../../../src/learnloop/attempts/evidence_capture.py), line 45)
- `HISTORICAL` ([src/learnloop/attempts/evidence_capture.py](../../../../../../src/learnloop/attempts/evidence_capture.py), line 46)
- `OBSERVED` ([src/learnloop/attempts/evidence_capture.py](../../../../../../src/learnloop/attempts/evidence_capture.py), line 47)
- `DOOR_DECISION` ([src/learnloop/attempts/evidence_capture.py](../../../../../../src/learnloop/attempts/evidence_capture.py), line 48)
- `NOT_EVALUATED` ([src/learnloop/attempts/evidence_capture.py](../../../../../../src/learnloop/attempts/evidence_capture.py), line 49)
- `_IDS` ([src/learnloop/attempts/evidence_capture.py](../../../../../../src/learnloop/attempts/evidence_capture.py), line 52)
- `_HISTORICAL` ([src/learnloop/attempts/evidence_capture.py](../../../../../../src/learnloop/attempts/evidence_capture.py), line 54)

### Explicit exports

`__all__` declares:

- `CAPTURE_VERSION`
- `HISTORICAL`
- `LEGACY`
- `at_eliciting_response`
- `at_exam_answer`
- `at_lesson_check`
- `at_lesson_probe`
- `at_practice_door`
- `at_self_grade_freeze`
- `at_teach_back_close`
- `historical`
- `historical_writer`
- `link_application`
- `payload_version`
- `revision_hash`
- `staged_exam_record`

## Internal implementation anchors

- `class _Capture` ([source](../../../../../../src/learnloop/attempts/evidence_capture.py), line 60)
- `_canonical(value: Any) -> str` ([source](../../../../../../src/learnloop/attempts/evidence_capture.py), line 82)
- `_unkeyed() -> str` ([source](../../../../../../src/learnloop/attempts/evidence_capture.py), line 97)
- `_item_reference_hash(item: Any) -> str | None` ([source](../../../../../../src/learnloop/attempts/evidence_capture.py), line 101)
- `_tag(vault: Any) -> str` ([source](../../../../../../src/learnloop/attempts/evidence_capture.py), line 109)
- `_skip(source: str, failure: BaseException) -> None` ([source](../../../../../../src/learnloop/attempts/evidence_capture.py), line 113)
- `_write(repository: Any, source: str, build: Callable[[], _Capture], *, clock: Clock | None) -> str | None` ([source](../../../../../../src/learnloop/attempts/evidence_capture.py), line 118) — The capture's unit: the payload built, canonicalized and hashed before the transaction; then, under its write lock, the fence asked without raising, the revision looked up (a found record is returned as it is: nothing is appended to it), and the knowledge, the anchors, the help…
- `_link(repository: Any, *, owner_kind: str, owner_id: str, record_id: str, clock: Clock | None) -> bool` ([source](../../../../../../src/learnloop/attempts/evidence_capture.py), line 161) — The application link, in a savepoint of the application's transaction; False when it was skipped.
- `_practice_help(draft: Any) -> Callable[[Any], tuple[Mapping[str, Any], Sequence[HelpRow]]]` ([source](../../../../../../src/learnloop/attempts/evidence_capture.py), line 185) — The door's help as it decided it, with the rows of its server fold read on the capture's connection by the fold's own row definition; the held and worked rows as the door's fold observed them.
- `_door_measurement(inputs: Any, decision: Any, measurement_key: Callable[[], str | None]) -> Callable[[], tuple[str | None, Mapping[str, Any]]]` ([source](../../../../../../src/learnloop/attempts/evidence_capture.py), line 218) — The measurement the door's decision named: the decision as it was taken, and its key read through the caller's ``measurement_key`` (whose delayed-check read goes through the repository's connection, inside the capture's unit the capture's own).
- `_reused_freeze(repository: Any, draft: Any) -> str | None` ([source](../../../../../../src/learnloop/attempts/evidence_capture.py), line 232) — A self-grade's freeze record this final submission may stand on: the same key, item and trace, and the same interpretation a live capture takes now.

## Who imports or calls it

> [!note] Static evidence boundary
> “Calls” below means a direct call through a statically imported name that the AST can resolve. Registry, entry-point, reflection, and string-based dispatch can add runtime consumers.

- [[Reference/Modules/learnloop/attempts/attempts|learnloop.attempts.attempts]] — imports `module`; statically calls `at_practice_door`, `link_application`
- [[Reference/Modules/learnloop/attempts/reveal_ledger|learnloop.attempts.reveal_ledger]] — imports `module`; statically calls `at_eliciting_response`
- [[Reference/Modules/learnloop/teacher/probes|learnloop.teacher.probes]] — imports `module`; statically calls `at_lesson_probe`
- [[Reference/Modules/learnloop/teacher/service|learnloop.teacher.service]] — imports `module`; statically calls `at_lesson_check`
- [[Reference/Modules/learnloop_sidecar/handlers/practice|learnloop_sidecar.handlers.practice]] — imports `module`; statically calls `at_self_grade_freeze`

## Dependencies

### LearnLoop dependencies

- [[Reference/Modules/learnloop/attempts/trace_evidence|learnloop.attempts.trace_evidence]] — imports `compose_learner_trace`; calls `compose_learner_trace`
- [[Reference/Modules/learnloop/clock|learnloop.clock]] — imports `Clock`, `utc_now_iso`; calls `utc_now_iso`
- [[Reference/Modules/learnloop/db/evidence_order|learnloop.db.evidence_order]] — imports `module`; calls `cutoff`
- [[Reference/Modules/learnloop/db/stores/evidence_submissions|learnloop.db.stores.evidence_submissions]] — imports `module`; calls `anchors`, `find_revision`, `insert_application`, `insert_record`, `record_identity`, `records_for_key`, `verdict_watermark`
- [[Reference/Modules/learnloop/db/stores/help_assists|learnloop.db.stores.help_assists]] — imports `fold_row_levels`; calls `fold_row_levels`
- [[Reference/Modules/learnloop/db/stores/source_service|learnloop.db.stores.source_service]] — imports `reference_content_hash`; calls `reference_content_hash`
- [[Reference/Modules/learnloop/db/writer_fence|learnloop.db.writer_fence]] — imports `module`; calls `would_refuse`
- [[Reference/Modules/learnloop/ids|learnloop.ids]] — imports `UlidStream`; calls `UlidStream`
- [[Reference/Modules/learnloop/serve_eligibility|learnloop.serve_eligibility]] — imports `trace_hash`; calls `trace_hash`

### Platform and third-party dependencies

- Standard library: `__future__`, `collections`, `contextlib`, `contextvars`, `dataclasses`, `functools`, `hashlib`, `json`, `logging`, `typing`
- Third party: none imported directly

## Larger workflow participation

Use this module in context through:

- [[Process Model Output]]
- [[Inspect Persistent State]]

Static participation evidence comes from [[Reference/Modules/learnloop/attempts/attempts|learnloop.attempts.attempts]], [[Reference/Modules/learnloop/attempts/reveal_ledger|learnloop.attempts.reveal_ledger]], [[Reference/Modules/learnloop/teacher/probes|learnloop.teacher.probes]], [[Reference/Modules/learnloop/teacher/service|learnloop.teacher.service]], [[Reference/Modules/learnloop_sidecar/handlers/practice|learnloop_sidecar.handlers.practice]].

The workflow notes own end-to-end sequencing; this reference owns only the module-level source map, contracts, and change surface.

## Tests that define behavior

- [tests/lesson_steps_ls6b_helpers.py](../../../../../../tests/lesson_steps_ls6b_helpers.py) — direct import
- [tests/test_lesson_steps_ls6b_capture.py](../../../../../../tests/test_lesson_steps_ls6b_capture.py) — direct import
  - `test_a_failed_capture_leaves_the_admission_without_a_record`
  - `test_a_resend_of_the_same_revision_finds_its_record_and_changed_words_make_another`
  - `test_a_skipped_live_capture_is_never_recorded_historical`
  - `test_two_lessons_check_references_are_their_own`
  - `test_unchanged_words_under_an_edited_item_are_another_revision`
- [tests/test_lesson_steps_ls6b_inertness.py](../../../../../../tests/test_lesson_steps_ls6b_inertness.py) — direct import
  - `test_a_shadow_write_that_fails_changes_neither_the_answer_nor_any_existing_table`
  - `test_an_outer_rollback_takes_the_shadow_writes_with_it`
  - `test_the_proof_detects_a_capture_that_draws_an_authoritative_id`
  - `test_the_proof_detects_a_decision_that_branches_on_the_record`

## Modification guidance

- Change evidence capture policy here when attempts owns the invariant; expose cross-domain use through public names and avoid new private or function-local dependency edges.
- Run the directly importing tests below, then the architecture/import-linter checks when imports or public ownership change.
- Treat `__all__` as an intentional compatibility surface and update consumers and documentation when it changes.

### Regeneration and review checklist

1. Modify [src/learnloop/attempts/evidence_capture.py](../../../../../../src/learnloop/attempts/evidence_capture.py) and its owning tests.
2. Regenerate [[Module Catalog]] so imports, symbols, source provenance, and test anchors remain current.
3. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_validate.py`.
4. If ownership or workflow behavior changed, update the linked canonical concept or workflow note—not a duplicate explanation here.
