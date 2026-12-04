---
title: "learnloop.db.stores.write_provenance"
type: "module-reference"
status: "current"
refactor_status: "ACTIVE"
version: "1.0.0"
source_path: "src/learnloop/db/stores/write_provenance.py"
source_paths:
  - "src/learnloop/db/stores/write_provenance.py"
generated: true
generated_at: "2026-11-02"
package: "learnloop.db.stores"
layer: "infrastructure"
concepts:
  - "State and Persistence"
  - "Architecture Overview"
workflows:
  - "Inspect Persistent State"
  - "Doctor Migrations and Recovery"
aliases:
  - "learnloop.db.stores.write_provenance module"
  - "src/learnloop/db/stores/write_provenance.py"
tags:
  - "docs/module"
  - "architecture/reference"
  - "refactor/active"
  - "layer/infrastructure"
  - "package/learnloop-db-stores"
---

# `learnloop.db.stores.write_provenance`

> [!info] Generated source reference
> Facts in this note are generated from the Python AST and repository tests, at the commit in [[Reference/_generated|Generated Reference Provenance]]. Purpose and change guidance are conservative inferences from those facts. Regenerate with `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_generate.py`; do not hand-edit generated sections.

Up: [[Reference/Modules/learnloop/db/stores/_package|learnloop.db.stores]] · Root: [[Module Catalog]] · Jump to [[#Public API|API]], [[#Who imports or calls it|callers]], [[#Tests that define behavior|tests]], or [[#Modification guidance|change guidance]].

## Why this module exists

`learnloop.db.stores.write_provenance` exists within [[Reference/Modules/learnloop/db/stores/_package|learnloop.db.stores]] to own the behavior summarized by its module contract: Write-time provenance of model-written text (spec_mcp_frontend_c1 §4.8).

The authoritative system-level explanation remains in [[State and Persistence]], [[Architecture Overview]]; this note records where this source module participates rather than restating those concepts.

^module-purpose

## Source facts

| Fact | Value |
|---|---|
| Source | [src/learnloop/db/stores/write_provenance.py](../../../../../../../src/learnloop/db/stores/write_provenance.py) |
| Source lines | 942 |
| Owning package | [[Reference/Modules/learnloop/db/stores/_package|learnloop.db.stores]] |
| Architecture layer | `infrastructure` |
| Refactor status | `ACTIVE` |

## Public API

- `text_sha256(text: Any) -> str | None` ([source](../../../../../../../src/learnloop/db/stores/write_provenance.py), line 93) — The hash a record keeps of the text it covers (exactly as stored).
- `source_ref(ref: Any) -> dict[str, Any] | None` ([source](../../../../../../../src/learnloop/db/stores/write_provenance.py), line 120) — A source ref as a record keeps it: where its text lies (extraction, spans, locator, revision, source), from a mapping or a vault model.
- `class Inputs` ([source](../../../../../../../src/learnloop/db/stores/write_provenance.py), line 145) — What a writer read (see the module doc).
  - `of(cls, *, answers: Mapping[str, Any] | Iterable[tuple[str, Any]]=(), items: Iterable[Any]=(), solution_items: Iterable[Any]=(), topics: Iterable[Any]=(), sources: Iterable[Any]=(), questions: Mapping[str, Any] | Iterable[tuple[str, Any]]=()) -> Inputs` (line 158; public)
  - `union(self, other: Inputs) -> Inputs` (line 191; public)
  - `empty(self) -> bool` (line 209; public)
  - `as_json(self) -> dict[str, Any]` (line 213; public)
  - `from_json(cls, value: Any) -> Inputs` (line 224; public)
- `class WriteRecord` ([source](../../../../../../../src/learnloop/db/stores/write_provenance.py), line 239) — A writer's closed record: its inputs, whether it could account for everything it read (``complete``; ``missing`` names what it could not), and the derived texts whose records were folded in (``derived_from``).
  - `incomplete(cls, reason: str, *, inputs: Inputs | None=None) -> WriteRecord` (line 250; public)
  - `join(self, *others: WriteRecord) -> WriteRecord` (line 253; public)
  - `with_inputs(self, inputs: Inputs) -> WriteRecord` (line 264; public)
  - `as_json(self) -> dict[str, Any]` (line 267; public) — A JSON form (a job's progress keeps a record across retries).
  - `from_json(cls, value: Any) -> WriteRecord` (line 274; public)
  - `as_row(self) -> dict[str, Any]` (line 288; public)
- `class StoredRecord` ([source](../../../../../../../src/learnloop/db/stores/write_provenance.py), line 298) — A text's provenance as stored: the union of every row written for it, and the hash of the text the LATEST row covers.
- `class CaptureIntegrityError(RuntimeError)` ([source](../../../../../../../src/learnloop/db/stores/write_provenance.py), line 308) — Recorded evidence is missing or inconsistent; only a live repair may replace it.
- `class ProvenanceWriteInReplay(CaptureIntegrityError)` ([source](../../../../../../../src/learnloop/db/stores/write_provenance.py), line 312) — A rebuild at the capture tag reached a write of input provenance: replay reproduces what live recorded and never records a model input itself, so the missing record needs a live repair, not a backfill.
- `no_provenance_writes(active: bool=True) -> Iterator[None]` ([source](../../../../../../../src/learnloop/db/stores/write_provenance.py), line 321) — Refuse every text-write record and input capture while this is open (an ordinary rebuild at the capture tag).
- `refuse_provenance_write_in_replay(what: str) -> None` ([source](../../../../../../../src/learnloop/db/stores/write_provenance.py), line 332)
- `class CapturedWriteRecord(WriteRecord)` ([source](../../../../../../../src/learnloop/db/stores/write_provenance.py), line 338) — A live producer's reference and ownership check, consumed at insertion.
- `carry_captures(connection: Any, kind: str, record_id: str, record: WriteRecord) -> WriteRecord` ([source](../../../../../../../src/learnloop/db/stores/write_provenance.py), line 345) — Carry exact source references when every origin row has frozen evidence (its own capture, or the one the capture tag's activation froze for a historical row: ``input_captures.origin_selections``).
- `record_text_write(connection: Any, *, kind: str, record_id: str, text: Any, writer: str, record: WriteRecord, capture_id: str | None=None, capture_selection: list[dict[str, Any]] | None=None, created_at: str | None=None, clock: Clock | None=None) -> str | None` ([source](../../../../../../../src/learnloop/db/stores/write_provenance.py), line 359) — Append one record for one text write, on the writer's own connection (so it commits, or rolls back, with the text).
- `stored_record(connection: Any, kind: str, record_id: str, *, capture_only: bool=False) -> StoredRecord | None` ([source](../../../../../../../src/learnloop/db/stores/write_provenance.py), line 429) — The union of every row written for one text, or None when none was.
- `attempt_items(connection: Any, attempt_ids: Iterable[Any]) -> dict[str, tuple[str | None, str | None]]` ([source](../../../../../../../src/learnloop/db/stores/write_provenance.py), line 468) — ``{attempt: (practice item, learning object)}`` for the attempts on record.
- `pinned_contract_ids(connection: Any, items: Mapping[str, Any]) -> dict[str, str]` ([source](../../../../../../../src/learnloop/db/stores/write_provenance.py), line 483) — ``{attempt: contract version}`` for the attempts (``{attempt: item}``) graded against exactly one assessment contract of their own item: the only affirmative record of the revision an answer was graded against (``learner_protection.pinned_contracts`` reads the same rule).
- `answer_inputs(connection: Any, attempt_ids: Iterable[Any], *, solution: bool=False) -> Inputs` ([source](../../../../../../../src/learnloop/db/stores/write_provenance.py), line 514) — The inputs of reading these answers: each answer under its pinned contract (``None`` without one), its item (named whether or not its question was read, so its keys filter the text), its topic, and with ``solution`` the item's rubric and reference solution.
- `grading_inputs(connection: Any, attempt_id: str, *, shown_history: Iterable[Any]=()) -> Inputs` ([source](../../../../../../../src/learnloop/db/stores/write_provenance.py), line 564) — What one grading read: the answer under its contract, its item's question, rubric and reference solution, its topic, and the prior answers it was shown (C4).
- `grading_in_progress(attempt_id: str, *, shown_history: Iterable[Any]=()) -> Iterator[None]` ([source](../../../../../../../src/learnloop/db/stores/write_provenance.py), line 582) — Declare the grading of ``attempt_id`` the caller is writing (with the C4 history its grader was shown) for the length of its transaction.
- `grading_record(connection: Any, attempt_id: str) -> WriteRecord` ([source](../../../../../../../src/learnloop/db/stores/write_provenance.py), line 595) — What the grader(s) of ``attempt_id`` read, for a text written from their output: the grading being written now (:func:`grading_in_progress`) and the recorded gradings (every grading since migration 205 records one in its own transaction), else what the grading's own ledger estab…
- `record_grading(connection: Any, *, attempt_id: str, writer: str, shown_history: Iterable[Any]=(), clock: Clock | None=None, capture_id: str | None=None) -> str | None` ([source](../../../../../../../src/learnloop/db/stores/write_provenance.py), line 627) — Record one grading of ``attempt_id`` in the grading's own transaction (call it on that transaction's connection, after the grade is written so its contract is pinned).
- `grading_mark(identity: Mapping[str, Iterable[Any]] | None=None) -> str` ([source](../../../../../../../src/learnloop/db/stores/write_provenance.py), line 662) — The identity of one attempt's grading as a reader saw it (``{part: values}``, :data:`_IDENTITY`); no rows at all is the ungraded mark.
- `grading_marks(connection: Any, attempt_ids: Iterable[Any] | None=None) -> dict[str, str]` ([source](../../../../../../../src/learnloop/db/stores/write_provenance.py), line 672) — ``{attempt: grading_mark}`` as they stand now: for ``attempt_ids`` (every one, the ungraded mark when it has no grading), or with None for every attempt that has any grading row.
- `read_snapshot(connection: Any) -> Iterator[Any]` ([source](../../../../../../../src/learnloop/db/stores/write_provenance.py), line 697) — One read transaction across the block, so every read in it sees one state of the database (codex re-review F3: a grading's payload and its identity are read together).
- `attempt_statement_refs(connection: Any, attempt_id: str, *, diagnosis_id: str | None=None, every_diagnosis: bool=False) -> tuple[Ref, ...]` ([source](../../../../../../../src/learnloop/db/stores/write_provenance.py), line 719) — Where an attempt's error-event causes were written: its grading, and the diagnosis whose causal view lies over them (``diagnosis_id``), or with ``every_diagnosis`` every completed live diagnosis of the attempt (an unresolved-cause factor's candidate set was drawn from whichever…
- `closure(connection: Any, refs: Iterable[Ref], *, texts: Mapping[Ref, Any] | None=None) -> WriteRecord` ([source](../../../../../../../src/learnloop/db/stores/write_provenance.py), line 740) — The joined records of the derived texts in ``refs`` (a writer that read them folds this into its own record).
- `fold_topic_records(connection: Any, record: WriteRecord, *, titles: Mapping[str, Iterable[Any]] | None=None) -> WriteRecord` ([source](../../../../../../../src/learnloop/db/stores/write_provenance.py), line 768) — ``record`` with the record of every topic it names that has one of its own folded in (a generated topic: its name was drafted, so a text that read it read what it was drafted from).
- `record_error_event_lineage(connection: Any, *, attempt_id: str, replaced: Iterable[Any], reminted: Iterable[Any], clock: Clock | None=None) -> int` ([source](../../../../../../../src/learnloop/db/stores/write_provenance.py), line 825) — Record what a regrade did to ``attempt_id``'s error events (Q9): every event it retired (one of the attempt's events before the regrade that is gone after it) is replaced by each event it minted, or, when it minted none (codex review F4: the regrade found no error), by nothing:…
- `replaced_error_event_attempts(connection: Any) -> dict[str, str]` ([source](../../../../../../../src/learnloop/db/stores/write_provenance.py), line 853) — ``{retired error-event id: its attempt}`` for every event a regrade retired, re-minted or not (Q9): a belief listing one still names its answer.
- `retired_error_event_ids(connection: Any, event_ids: Iterable[Any]) -> frozenset[str]` ([source](../../../../../../../src/learnloop/db/stores/write_provenance.py), line 864) — The listed ids a regrade retired with no replacement: the answer they belonged to has no error now (codex review F4).
- `current_error_event_ids(connection: Any, event_ids: Iterable[Any]) -> dict[str, tuple[str, ...]]` ([source](../../../../../../../src/learnloop/db/stores/write_provenance.py), line 880) — ``{listed id: the error events it stands for now}``: an event still on record stands for itself; a replaced one for the events that replaced it, followed through every later regrade (Q9).

### Module constants

- `PROVENANCE_VERSION` ([src/learnloop/db/stores/write_provenance.py](../../../../../../../src/learnloop/db/stores/write_provenance.py), line 64)
- `TEXT_KINDS` ([src/learnloop/db/stores/write_provenance.py](../../../../../../../src/learnloop/db/stores/write_provenance.py), line 67)
- `GRADING` ([src/learnloop/db/stores/write_provenance.py](../../../../../../../src/learnloop/db/stores/write_provenance.py), line 78)
- `KINDS` ([src/learnloop/db/stores/write_provenance.py](../../../../../../../src/learnloop/db/stores/write_provenance.py), line 79)
- `NO_RECORD` ([src/learnloop/db/stores/write_provenance.py](../../../../../../../src/learnloop/db/stores/write_provenance.py), line 82)
- `TEXT_CHANGED` ([src/learnloop/db/stores/write_provenance.py](../../../../../../../src/learnloop/db/stores/write_provenance.py), line 83)
- `GRADING_UNRECORDED` ([src/learnloop/db/stores/write_provenance.py](../../../../../../../src/learnloop/db/stores/write_provenance.py), line 84)
- `NAME_UNCOVERED` ([src/learnloop/db/stores/write_provenance.py](../../../../../../../src/learnloop/db/stores/write_provenance.py), line 87)
- `_CHUNK` ([src/learnloop/db/stores/write_provenance.py](../../../../../../../src/learnloop/db/stores/write_provenance.py), line 90)
- `_NO_PROVENANCE_WRITES` ([src/learnloop/db/stores/write_provenance.py](../../../../../../../src/learnloop/db/stores/write_provenance.py), line 317)
- `_COLUMNS` ([src/learnloop/db/stores/write_provenance.py](../../../../../../../src/learnloop/db/stores/write_provenance.py), line 415)
- `_PENDING_GRADINGS` ([src/learnloop/db/stores/write_provenance.py](../../../../../../../src/learnloop/db/stores/write_provenance.py), line 578)
- `_IDENTITY` ([src/learnloop/db/stores/write_provenance.py](../../../../../../../src/learnloop/db/stores/write_provenance.py), line 649)
- `UNIDENTIFIED_GRADING` ([src/learnloop/db/stores/write_provenance.py](../../../../../../../src/learnloop/db/stores/write_provenance.py), line 659)

### Explicit exports

`__all__` declares:

- `GRADING`
- `GRADING_UNRECORDED`
- `KINDS`
- `NAME_UNCOVERED`
- `NO_RECORD`
- `PROVENANCE_VERSION`
- `TEXT_CHANGED`
- `TEXT_KINDS`
- `UNIDENTIFIED_GRADING`
- `Inputs`
- `Ref`
- `StoredRecord`
- `WriteRecord`
- `answer_inputs`
- `attempt_items`
- `attempt_statement_refs`
- `closure`
- `current_error_event_ids`
- `fold_topic_records`
- `grading_in_progress`
- `grading_inputs`
- `grading_mark`
- `grading_marks`
- `grading_record`
- `pinned_contract_ids`
- `read_snapshot`
- `record_error_event_lineage`
- `record_grading`
- `record_text_write`
- `replaced_error_event_attempts`
- `retired_error_event_ids`
- `source_ref`
- `stored_record`
- `text_sha256`

## Internal implementation anchors

- `_table(connection: Any, name: str) -> bool` ([source](../../../../../../../src/learnloop/db/stores/write_provenance.py), line 101)
- `_marks(values: Sequence[Any]) -> str` ([source](../../../../../../../src/learnloop/db/stores/write_provenance.py), line 107)
- `_contracts(values: Iterable[Any]) -> tuple[str | None, ...]` ([source](../../../../../../../src/learnloop/db/stores/write_provenance.py), line 111)
- `_source_key(ref: Mapping[str, Any]) -> str` ([source](../../../../../../../src/learnloop/db/stores/write_provenance.py), line 116)
- `_decode(row: Mapping[str, Any]) -> WriteRecord` ([source](../../../../../../../src/learnloop/db/stores/write_provenance.py), line 418)
- `_has_model_grade(connection: Any, attempt_id: str) -> bool` ([source](../../../../../../../src/learnloop/db/stores/write_provenance.py), line 534)
- `_c4_history(connection: Any, attempt_id: str) -> list[str] | None` ([source](../../../../../../../src/learnloop/db/stores/write_provenance.py), line 546)

## Who imports or calls it

> [!note] Static evidence boundary
> “Calls” below means a direct call through a statically imported name that the AST can resolve. Registry, entry-point, reflection, and string-based dispatch can add runtime consumers.

- [[Reference/Modules/learnloop/attempts/attempts|learnloop.attempts.attempts]] — imports `grading_in_progress`, `record_grading`; statically calls `grading_in_progress`, `record_grading`
- [[Reference/Modules/learnloop/attempts/input_capture|learnloop.attempts.input_capture]] — imports `Inputs`, `WriteRecord`, `answer_inputs`; statically calls `WriteRecord`, `answer_inputs`
- [[Reference/Modules/learnloop/attempts/regrade|learnloop.attempts.regrade]] — imports `grading_in_progress`, `record_error_event_lineage`, `record_grading`; statically calls `grading_in_progress`, `record_error_event_lineage`, `record_grading`
- [[Reference/Modules/learnloop/confidence_events|learnloop.confidence_events]] — imports `read_snapshot`; statically calls `read_snapshot`
- [[Reference/Modules/learnloop/daily_plan/router_card|learnloop.daily_plan.router_card]] — imports `read_snapshot`; statically calls `read_snapshot`
- [[Reference/Modules/learnloop/db/stores/causal|learnloop.db.stores.causal]] — imports `carry_captures`, `closure`, `record_text_write`, `stored_record`; statically calls `carry_captures`, `closure`, `record_text_write`, `stored_record`
- [[Reference/Modules/learnloop/db/stores/content|learnloop.db.stores.content]] — imports `record_text_write`; statically calls `record_text_write`
- [[Reference/Modules/learnloop/db/stores/input_captures|learnloop.db.stores.input_captures]] — imports `CaptureIntegrityError`, `Inputs`, `WriteRecord`, `_decode`, `refuse_provenance_write_in_replay`; statically calls `CaptureIntegrityError`, `WriteRecord`, `_decode`, `refuse_provenance_write_in_replay`
- [[Reference/Modules/learnloop/db/stores/legacy_captures|learnloop.db.stores.legacy_captures]] — imports `WriteRecord`, `_decode`; statically calls `_decode`
- [[Reference/Modules/learnloop/db/stores/questions|learnloop.db.stores.questions]] — imports `pinned_contract_ids`; statically calls `pinned_contract_ids`
- [[Reference/Modules/learnloop/diagnosis/causal_attribution|learnloop.diagnosis.causal_attribution]] — imports `attempt_statement_refs`, `closure`, `fold_topic_records`; statically calls `attempt_statement_refs`, `closure`, `fold_topic_records`
- [[Reference/Modules/learnloop/diagnosis/copy_capture|learnloop.diagnosis.copy_capture]] — imports `CapturedWriteRecord`, `WriteRecord`; statically calls `CapturedWriteRecord`, `WriteRecord`
- [[Reference/Modules/learnloop/diagnosis/error_hunt|learnloop.diagnosis.error_hunt]] — imports `GRADING`, `closure`; statically calls `closure`
- [[Reference/Modules/learnloop/diagnosis/misconceptions|learnloop.diagnosis.misconceptions]] — imports `Inputs`, `WriteRecord`, `closure`, `fold_topic_records`; statically calls `WriteRecord`, `closure`, `fold_topic_records`
- [[Reference/Modules/learnloop/diagnosis/split/capture|learnloop.diagnosis.split.capture]] — imports `WriteRecord`
- [[Reference/Modules/learnloop/diagnosis/split/history|learnloop.diagnosis.split.history]] — imports `UNIDENTIFIED_GRADING`, `grading_marks`, `read_snapshot`, `replaced_error_event_attempts`; statically calls `grading_marks`, `read_snapshot`, `replaced_error_event_attempts`
- [[Reference/Modules/learnloop/diagnosis/split/jobs|learnloop.diagnosis.split.jobs]] — imports `WriteRecord`, `record_text_write`; statically calls `record_text_write`
- [[Reference/Modules/learnloop/diagnosis/split/live|learnloop.diagnosis.split.live]] — imports `grading_marks`, `read_snapshot`; statically calls `grading_marks`, `read_snapshot`
- [[Reference/Modules/learnloop/diagnosis/split/provenance|learnloop.diagnosis.split.provenance]] — imports `GRADING`, `Inputs`, `UNIDENTIFIED_GRADING`, `WriteRecord`, `answer_inputs`, `attempt_statement_refs`, `closure`, `fold_topic_records`, `grading_mark`, `grading_marks`, `read_snapshot`; statically calls `WriteRecord`, `answer_inputs`, `attempt_statement_refs`, `closure`, `fold_topic_records`, `grading_mark`, `grading_marks`, `read_snapshot`
- [[Reference/Modules/learnloop/diagnosis/text_gaps/actions|learnloop.diagnosis.text_gaps.actions]] — imports `WriteRecord`
- [[Reference/Modules/learnloop/diagnosis/text_gaps/capture|learnloop.diagnosis.text_gaps.capture]] — imports `WriteRecord`, `grading_marks`; statically calls `WriteRecord`, `grading_marks`
- [[Reference/Modules/learnloop/diagnosis/text_gaps/pipeline|learnloop.diagnosis.text_gaps.pipeline]] — imports `WriteRecord`, `record_text_write`; statically calls `record_text_write`
- [[Reference/Modules/learnloop/diagnosis/text_gaps/provenance|learnloop.diagnosis.text_gaps.provenance]] — imports `GRADING`, `Inputs`, `WriteRecord`, `answer_inputs`, `closure`, `fold_topic_records`, `source_ref`; statically calls `WriteRecord`, `answer_inputs`, `closure`, `fold_topic_records`, `source_ref`
- [[Reference/Modules/learnloop/diagnosis/text_gaps/sources|learnloop.diagnosis.text_gaps.sources]] — imports `read_snapshot`; statically calls `read_snapshot`
- [[Reference/Modules/learnloop/figures/learner_state|learnloop.figures.learner_state]] — imports `Inputs`, `stored_record`; statically calls `Inputs`, `stored_record`
- [[Reference/Modules/learnloop/followup_run/authoring|learnloop.followup_run.authoring]] — imports `Inputs`, `stored_record`, `text_sha256`; statically calls `Inputs`, `stored_record`, `text_sha256`
- [[Reference/Modules/learnloop/input_capture|learnloop.input_capture]] — imports `WriteRecord`, `fold_topic_records`, `grading_marks`; statically calls `WriteRecord`, `fold_topic_records`, `grading_marks`
- [[Reference/Modules/learnloop/learner/lesson_weight|learnloop.learner.lesson_weight]] — imports `read_snapshot`; statically calls `read_snapshot`
- [[Reference/Modules/learnloop/learner_context|learnloop.learner_context]] — imports `stored_record`, `text_sha256`; statically calls `stored_record`, `text_sha256`
- [[Reference/Modules/learnloop/learner_protection|learnloop.learner_protection]] — imports `pinned_contract_ids`; statically calls `pinned_contract_ids`
- [[Reference/Modules/learnloop/recognition/ledger|learnloop.recognition.ledger]] — imports `pinned_contract_ids`; statically calls `pinned_contract_ids`
- [[Reference/Modules/learnloop/substrate/rebuild_orchestrator|learnloop.substrate.rebuild_orchestrator]] — imports `no_provenance_writes`; statically calls `no_provenance_writes`
- [[Reference/Modules/learnloop/teacher/diagnosed_sources|learnloop.teacher.diagnosed_sources]] — imports `stored_record`; statically calls `stored_record`

## Dependencies

### LearnLoop dependencies

- [[Reference/Modules/learnloop/clock|learnloop.clock]] — imports `Clock`, `utc_now_iso`; calls `utc_now_iso`
- [[Reference/Modules/learnloop/db/stores/input_captures|learnloop.db.stores.input_captures]] — imports `CaptureIntegrityError`, `REFERENCE_VERSION`, `canonical`, `legacy_for_write`, `origin_selections`, `resolve_references`; calls `canonical`, `legacy_for_write`, `origin_selections`, `resolve_references`
- [[Reference/Modules/learnloop/ids|learnloop.ids]] — imports `new_ulid`; calls `new_ulid`

### Platform and third-party dependencies

- Standard library: `__future__`, `collections`, `contextlib`, `contextvars`, `dataclasses`, `hashlib`, `json`, `typing`
- Third party: none imported directly

## Larger workflow participation

Use this module in context through:

- [[Inspect Persistent State]]
- [[Doctor Migrations and Recovery]]

Static participation evidence comes from [[Reference/Modules/learnloop/attempts/attempts|learnloop.attempts.attempts]], [[Reference/Modules/learnloop/attempts/input_capture|learnloop.attempts.input_capture]], [[Reference/Modules/learnloop/attempts/regrade|learnloop.attempts.regrade]], [[Reference/Modules/learnloop/confidence_events|learnloop.confidence_events]], [[Reference/Modules/learnloop/daily_plan/router_card|learnloop.daily_plan.router_card]] and 28 more.

The workflow notes own end-to-end sequencing; this reference owns only the module-level source map, contracts, and change surface.

## Tests that define behavior

- [tests/diagnosis_input_provenance_helpers.py](../../../../../../../tests/diagnosis_input_provenance_helpers.py) — direct import
- [tests/identity_pins_helpers.py](../../../../../../../tests/identity_pins_helpers.py) — direct import
- [tests/joint_grading_helpers.py](../../../../../../../tests/joint_grading_helpers.py) — direct import
- [tests/test_capture_payload_states.py](../../../../../../../tests/test_capture_payload_states.py) — direct import
- [tests/test_capture_tag_activation.py](../../../../../../../tests/test_capture_tag_activation.py) — direct import
  - `test_a_missing_mandatory_capture_is_reported_and_never_reconstructed`
  - `test_a_vault_at_the_tag_without_its_activation_is_refused_rather_than_backfilled`
- [tests/test_capture_transport.py](../../../../../../../tests/test_capture_transport.py) — direct import
  - `test_capture_failure_prevents_physical_send`
  - `test_physical_and_corrected_requests_freeze_before_send`
  - `test_physical_envelope_includes_instructions_outside_input`
- [tests/test_diagnosis_input_provenance.py](../../../../../../../tests/test_diagnosis_input_provenance.py) — direct import
  - `test_f5_replay_never_reads_the_switch_or_the_records`
- [tests/test_diagnostic_augmentation.py](../../../../../../../tests/test_diagnostic_augmentation.py) — direct import
  - `test_a_committed_joint_grade_carries_its_receipt_and_grading_record`
- [tests/test_followup_fg1c_codex_review.py](../../../../../../../tests/test_followup_fg1c_codex_review.py) — direct import
- [tests/test_followup_reserved_only.py](../../../../../../../tests/test_followup_reserved_only.py) — direct import
  - `test_a_vault_with_exam_attempts_and_incomplete_records_reaches_the_probe_lane`
- [tests/test_followups_nov2_figure_provenance.py](../../../../../../../tests/test_followups_nov2_figure_provenance.py) — direct import
  - `test_a_lesson_figure_keeps_its_record_and_is_rechecked_by_its_learner_inputs`
  - `test_a_press_of_the_same_input_never_backfills_the_marked_row_and_builds_afresh`
- [tests/test_gap_reader_capture.py](../../../../../../../tests/test_gap_reader_capture.py) — direct import
  - `test_candidate_and_gap_roll_back_together_but_keep_the_paid_reading_capture`
  - `test_predecessor_worker_does_not_capture_or_change_checkpoint_shape`
- [tests/test_ih7_lesson_sources_follow_diagnosis.py](../../../../../../../tests/test_ih7_lesson_sources_follow_diagnosis.py) — direct import
  - `test_a_statement_whose_inputs_cannot_be_established_is_not_searched`
- [tests/test_input_capture_context.py](../../../../../../../tests/test_input_capture_context.py) — direct import
  - `test_authoritative_contract_is_retained_alongside_rendered_item`
  - `test_non_answer_dependencies_retain_each_shown_revision`
  - `test_pinned_source_and_question_revisions_are_not_discarded`
  - `test_prior_read_needs_every_dependency_stamp`
  - `test_safe_name_and_non_ascii_bytes_are_preserved`
  - `test_shown_name_is_checked_even_if_another_fragment_folded_the_topic`
  - `test_source_inventory_keeps_missing_spans_visible`
- [tests/test_input_capture_migration.py](../../../../../../../tests/test_input_capture_migration.py) — direct import
  - `test_migration_preserves_raw_evidence_without_backfill`
- [tests/test_input_capture_rebuild.py](../../../../../../../tests/test_input_capture_rebuild.py) — direct import
  - `test_rebuild_reports_missing_capture_before_projection_writes`
- [tests/test_input_capture_store.py](../../../../../../../tests/test_input_capture_store.py) — direct import
  - `test_a_captured_grading_never_reopens_a_current_c4_head`
  - `test_capture_and_delayed_output_refuse_a_stale_writer`
  - `test_empty_selection_cannot_promote_an_incomplete_capture`
  - `test_legacy_reconstruction_preserves_evidence_and_every_union_contribution`
  - `test_missing_or_unreadable_c4_is_incomplete`
  - `test_nested_legacy_c4_keeps_edges_and_never_invents_dependency_contracts`
  - `test_output_reference_fails_closed_for_old_decoders_and_resolves_for_new`
  - `test_rebuild_validation_never_writes_or_reconstructs`
  - `test_text_reference_cannot_be_replaced_with_recursive_triggers_off`
- [tests/test_learner_data_relax_2.py](../../../../../../../tests/test_learner_data_relax_2.py) — direct import
- [tests/test_learner_protection_predicates.py](../../../../../../../tests/test_learner_protection_predicates.py) — direct import
  - `test_an_answer_graded_against_another_items_contract_has_no_pinned_question`
- [tests/test_legacy_capture_certification.py](../../../../../../../tests/test_legacy_capture_certification.py) — direct import
  - `test_a_c4_history_answer_is_never_certified_even_with_a_payload`
  - `test_a_copy_is_certified_when_every_origin_is_and_its_words_are_in_that_origin_s_output`
  - `test_a_grading_row_is_certified_by_its_own_evidence_rows_pin`
  - `test_a_learner_text_and_a_source_are_never_certified_by_origin_or_payload`
  - `test_a_write_its_one_producing_call_proves_is_certified`
  - `test_reconstruction_runs_once_reads_no_current_title_as_evidence_and_keeps_rows_verbatim`
- [tests/test_split_diagnosis_capture.py](../../../../../../../tests/test_split_diagnosis_capture.py) — direct import
  - `test_nested_producer_race_is_frozen_or_explicitly_incomplete`

## Modification guidance

- Change persistence mechanics or the owning table-family API here. Schema changes must include a migration, an explicit table role, and rebuild/compatibility review.
- Run the directly importing tests below, then the architecture/import-linter checks when imports or public ownership change.
- Treat `__all__` as an intentional compatibility surface and update consumers and documentation when it changes.

### Regeneration and review checklist

1. Modify [src/learnloop/db/stores/write_provenance.py](../../../../../../../src/learnloop/db/stores/write_provenance.py) and its owning tests.
2. Regenerate [[Module Catalog]] so imports, symbols, source provenance, and test anchors remain current.
3. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_validate.py`.
4. If ownership or workflow behavior changed, update the linked canonical concept or workflow note—not a duplicate explanation here.
