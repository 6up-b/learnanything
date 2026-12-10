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

`learnloop.attempts.evidence_capture` exists within [[Reference/Modules/learnloop/attempts/_package|learnloop.attempts]] to own the behavior summarized by its module contract: The submission record: what a submission was when its evidence became final at the server, captured once and kept whole.

The authoritative system-level explanation remains in [[Learning System]]; this note records where this source module participates rather than restating those concepts.

^module-purpose

## Source facts

| Fact | Value |
|---|---|
| Source | [src/learnloop/attempts/evidence_capture.py](../../../../../../src/learnloop/attempts/evidence_capture.py) |
| Source lines | 371 |
| Owning package | [[Reference/Modules/learnloop/attempts/_package|learnloop.attempts]] |
| Architecture layer | `domain` |
| Refactor status | `ACTIVE` |

## Public API

- `payload_version(source: str) -> str` ([source](../../../../../../src/learnloop/attempts/evidence_capture.py), line 97)
- `revision_hash(source: str, payload: Mapping[str, Any], binding: Mapping[str, Any]) -> str` ([source](../../../../../../src/learnloop/attempts/evidence_capture.py), line 101) — The revision's identity: SHA-256 over the payload's version and the canonical payload and binding.
- `assessment(vault: Any, item: Any) -> dict[str, Any]` ([source](../../../../../../src/learnloop/attempts/evidence_capture.py), line 116) — What an answer is assessed against, over-inclusively: the whole item as the vault loads it (every field a grader could read: prompt, expected answer, error-hunt solution, trace contract, required method, rubric, mode) and the rubric it is graded by, a practice mode's default rub…
- `at_practice_door(vault: Any, repository: Any, draft: Any, *, item: Any, rubric: Any, learning_object_id: str | None, inputs: Any, decision: Any, measurement_key: Callable[[], str | None]) -> Any` ([source](../../../../../../src/learnloop/attempts/evidence_capture.py), line 266) — The record of a live door's submission at its first decision, before grading: ``draft`` with the record's id (unchanged otherwise), or ``draft`` itself when the capture was skipped.
- `at_self_grade_freeze(vault: Any, repository: Any, *, item: Any, session_id: str | None, submission_id: str, answer_md: str, explanation_md: str | None) -> str | None` ([source](../../../../../../src/learnloop/attempts/evidence_capture.py), line 299) — The record of a plain self-grade's frozen trace, after the freeze is saved and before the key is shown.
- `at_teach_back_close(vault: Any, repository: Any, *, item: Any, conversation_id: str | None, transcript_md: str, asked_criteria: Sequence[Any], session_id: str | None, evidence_origin: str) -> str | None` ([source](../../../../../../src/learnloop/attempts/evidence_capture.py), line 319) — The record of a teach-back's close, once its transcript is rendered and before grading: keyed by the conversation; a close with no conversation id is its own identity, as its paid-result recovery treats it.
- `at_lesson_check(vault: Any, repository: Any, *, lesson_id: str, check_ref: str, item: Any, answer: str) -> str | None` ([source](../../../../../../src/learnloop/attempts/evidence_capture.py), line 343) — The record of a lesson check's answer at its acceptance, before grading.
- `at_lesson_probe(vault: Any, repository: Any, *, lesson_id: str, probe_id: str, attempt_id: str, item: Any, answer: str) -> str | None` ([source](../../../../../../src/learnloop/attempts/evidence_capture.py), line 357) — The record of a lesson probe's answer at its acceptance, before grading.

### Module constants

- `LOG` ([src/learnloop/attempts/evidence_capture.py](../../../../../../src/learnloop/attempts/evidence_capture.py), line 43)
- `CAPTURE_VERSION` ([src/learnloop/attempts/evidence_capture.py](../../../../../../src/learnloop/attempts/evidence_capture.py), line 47)
- `LEGACY` ([src/learnloop/attempts/evidence_capture.py](../../../../../../src/learnloop/attempts/evidence_capture.py), line 48)
- `DOOR` ([src/learnloop/attempts/evidence_capture.py](../../../../../../src/learnloop/attempts/evidence_capture.py), line 51)
- `AT_CAPTURE` ([src/learnloop/attempts/evidence_capture.py](../../../../../../src/learnloop/attempts/evidence_capture.py), line 52)
- `DOOR_OBSERVED` ([src/learnloop/attempts/evidence_capture.py](../../../../../../src/learnloop/attempts/evidence_capture.py), line 53)
- `DERIVED_FROM_DOOR` ([src/learnloop/attempts/evidence_capture.py](../../../../../../src/learnloop/attempts/evidence_capture.py), line 54)
- `NOT_EVALUATED` ([src/learnloop/attempts/evidence_capture.py](../../../../../../src/learnloop/attempts/evidence_capture.py), line 55)
- `SIMULATOR` ([src/learnloop/attempts/evidence_capture.py](../../../../../../src/learnloop/attempts/evidence_capture.py), line 57)
- `_IDS` ([src/learnloop/attempts/evidence_capture.py](../../../../../../src/learnloop/attempts/evidence_capture.py), line 60)
- `_ANCHORS` ([src/learnloop/attempts/evidence_capture.py](../../../../../../src/learnloop/attempts/evidence_capture.py), line 64)

### Explicit exports

`__all__` declares:

- `CAPTURE_VERSION`
- `LEGACY`
- `assessment`
- `at_lesson_check`
- `at_lesson_probe`
- `at_practice_door`
- `at_self_grade_freeze`
- `at_teach_back_close`
- `payload_version`
- `revision_hash`

## Internal implementation anchors

- `_not_evaluated(_connection: Any) -> tuple[Mapping[str, Any], Sequence[HelpRow]]` ([source](../../../../../../src/learnloop/attempts/evidence_capture.py), line 68)
- `_no_measurement() -> tuple[str | None, Mapping[str, Any]]` ([source](../../../../../../src/learnloop/attempts/evidence_capture.py), line 72)
- `class _Capture` ([source](../../../../../../src/learnloop/attempts/evidence_capture.py), line 77)
- `_canonical(value: Any) -> str` ([source](../../../../../../src/learnloop/attempts/evidence_capture.py), line 93)
- `_digest(value: Any) -> str | None` ([source](../../../../../../src/learnloop/attempts/evidence_capture.py), line 108) — A rubric's content digest, by the vault's own content hash (the one item revisions use).
- `_unkeyed() -> str` ([source](../../../../../../src/learnloop/attempts/evidence_capture.py), line 124)
- `_tag(vault: Any) -> str` ([source](../../../../../../src/learnloop/attempts/evidence_capture.py), line 128)
- `_skip(source: str, reason: str) -> None` ([source](../../../../../../src/learnloop/attempts/evidence_capture.py), line 132)
- `_unsupported(repository: Any) -> str | None` ([source](../../../../../../src/learnloop/attempts/evidence_capture.py), line 137) — Why a capture must not run on the repository's connection now, or None: a transaction is already open on it (joining it would put the answer's work at the capture's risk), or the connection is not under Python's legacy transaction control (with ``autocommit`` set, the capture's…
- `_write(repository: Any, source: str, build: Callable[[], _Capture]) -> str | None` ([source](../../../../../../src/learnloop/attempts/evidence_capture.py), line 161) — The capture's own transaction: the payload built, canonicalized and hashed first; then, under its write lock, the fence's answer (a write only on a clear yes), the revision looked up by its exact identity (a found record is returned as it is: nothing is appended to it), and the…
- `_practice_help(draft: Any) -> Callable[[Any], tuple[Mapping[str, Any], Sequence[HelpRow]]]` ([source](../../../../../../src/learnloop/attempts/evidence_capture.py), line 211) — The door's help, each part with its own provenance: the counts as the door decided them, the server fold's rows read inside the capture by the fold's own row definition (they may differ from the counts: a hint delivered since the door's read is a row the count did not see), and…
- `_door_measurement(inputs: Any, decision: Any, measurement_key: Callable[[], str | None]) -> Callable[[], tuple[str | None, Mapping[str, Any]]]` ([source](../../../../../../src/learnloop/attempts/evidence_capture.py), line 249) — The measurement, in two parts: the decision as the door took it (before the capture), and its key through the caller's ``measurement_key``: a cold task's key is derived from the door's own inputs (the task the decision answers), while a delayed check's key, or its absence, comes…

## Who imports or calls it

> [!note] Static evidence boundary
> “Calls” below means a direct call through a statically imported name that the AST can resolve. Registry, entry-point, reflection, and string-based dispatch can add runtime consumers.

- [[Reference/Modules/learnloop/attempts/attempts|learnloop.attempts.attempts]] — imports `module`; statically calls `at_practice_door`
- [[Reference/Modules/learnloop/teacher/probes|learnloop.teacher.probes]] — imports `module`; statically calls `at_lesson_probe`
- [[Reference/Modules/learnloop/teacher/service|learnloop.teacher.service]] — imports `module`; statically calls `at_lesson_check`
- [[Reference/Modules/learnloop_sidecar/handlers/practice|learnloop_sidecar.handlers.practice]] — imports `module`; statically calls `at_self_grade_freeze`

## Dependencies

### LearnLoop dependencies

- [[Reference/Modules/learnloop/attempts/trace_evidence|learnloop.attempts.trace_evidence]] — imports `compose_learner_trace`; calls `compose_learner_trace`
- [[Reference/Modules/learnloop/clock|learnloop.clock]] — imports `utc_now_iso`; calls `utc_now_iso`
- [[Reference/Modules/learnloop/db/evidence_order|learnloop.db.evidence_order]] — imports `module`; calls `cutoff`
- [[Reference/Modules/learnloop/db/scopes|learnloop.db.scopes]] — imports `OwnedConnection`
- [[Reference/Modules/learnloop/db/stores/evidence_submissions|learnloop.db.stores.evidence_submissions]] — imports `module`; calls `anchors`, `find_revision`, `insert_record`, `verdict_watermark`
- [[Reference/Modules/learnloop/db/stores/help_assists|learnloop.db.stores.help_assists]] — imports `fold_row_levels`; calls `fold_row_levels`
- [[Reference/Modules/learnloop/db/writer_fence|learnloop.db.writer_fence]] — imports `module`; calls `allows_optional_write`
- [[Reference/Modules/learnloop/ids|learnloop.ids]] — imports `UlidStream`; calls `UlidStream`
- [[Reference/Modules/learnloop/serve_eligibility|learnloop.serve_eligibility]] — imports `trace_hash`; calls `trace_hash`
- [[Reference/Modules/learnloop/vault/hashes|learnloop.vault.hashes]] — imports `content_hash`; calls `content_hash`

### Platform and third-party dependencies

- Standard library: `__future__`, `collections`, `dataclasses`, `hashlib`, `json`, `logging`, `sqlite3`, `typing`
- Third party: none imported directly

## Larger workflow participation

Use this module in context through:

- [[Process Model Output]]
- [[Inspect Persistent State]]

Static participation evidence comes from [[Reference/Modules/learnloop/attempts/attempts|learnloop.attempts.attempts]], [[Reference/Modules/learnloop/teacher/probes|learnloop.teacher.probes]], [[Reference/Modules/learnloop/teacher/service|learnloop.teacher.service]], [[Reference/Modules/learnloop_sidecar/handlers/practice|learnloop_sidecar.handlers.practice]].

The workflow notes own end-to-end sequencing; this reference owns only the module-level source map, contracts, and change surface.

## Tests that define behavior

- [tests/lesson_steps_ls6b_helpers.py](../../../../../../tests/lesson_steps_ls6b_helpers.py) — direct import
- [tests/test_lesson_steps_ls6b_capture.py](../../../../../../tests/test_lesson_steps_ls6b_capture.py) — direct import
  - `test_a_delayed_checks_key_is_labelled_as_read_at_capture`
  - `test_a_failed_capture_leaves_the_admission_without_a_record`
  - `test_a_resend_of_the_same_revision_finds_its_record_and_changed_words_make_another`
  - `test_two_lessons_check_references_are_their_own`
  - `test_unchanged_words_under_a_changed_default_rubric_are_another_revision`
  - `test_unchanged_words_under_an_edited_item_are_another_revision`
- [tests/test_lesson_steps_ls6b_inertness.py](../../../../../../tests/test_lesson_steps_ls6b_inertness.py) — direct import
  - `test_a_database_held_by_a_second_connection_during_the_capture_leaves_the_whole_answer_as_the_stub_does`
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
