---
title: "learnloop.db.stores.provenance_records"
type: "module-reference"
status: "current"
refactor_status: "ACTIVE"
version: "1.0.0"
source_path: "src/learnloop/db/stores/provenance_records.py"
source_paths:
  - "src/learnloop/db/stores/provenance_records.py"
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
  - "learnloop.db.stores.provenance_records module"
  - "src/learnloop/db/stores/provenance_records.py"
tags:
  - "docs/module"
  - "architecture/reference"
  - "refactor/active"
  - "layer/infrastructure"
  - "package/learnloop-db-stores"
---

# `learnloop.db.stores.provenance_records`

> [!info] Generated source reference
> Facts in this note are generated from the Python AST and repository tests, at the commit in [[Reference/_generated|Generated Reference Provenance]]. Purpose and change guidance are conservative inferences from those facts. Regenerate with `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_generate.py`; do not hand-edit generated sections.

Up: [[Reference/Modules/learnloop/db/stores/_package|learnloop.db.stores]] · Root: [[Module Catalog]] · Jump to [[#Public API|API]], [[#Who imports or calls it|callers]], [[#Tests that define behavior|tests]], or [[#Modification guidance|change guidance]].

## Why this module exists

`learnloop.db.stores.provenance_records` exists within [[Reference/Modules/learnloop/db/stores/_package|learnloop.db.stores]] to own the behavior summarized by its module contract: Shared provenance values, decoding and replay write guard; independent of either store.

The authoritative system-level explanation remains in [[State and Persistence]], [[Architecture Overview]]; this note records where this source module participates rather than restating those concepts.

^module-purpose

## Source facts

| Fact | Value |
|---|---|
| Source | [src/learnloop/db/stores/provenance_records.py](../../../../../../../src/learnloop/db/stores/provenance_records.py) |
| Source lines | 259 |
| Owning package | [[Reference/Modules/learnloop/db/stores/_package|learnloop.db.stores]] |
| Architecture layer | `infrastructure` |
| Refactor status | `ACTIVE` |

## Public API

- `source_ref(ref: Any) -> dict[str, Any] | None` ([source](../../../../../../../src/learnloop/db/stores/provenance_records.py), line 24) — A source ref as a record keeps it: where its text lies (extraction, spans, locator, revision, source), from a mapping or a vault model.
- `class Inputs` ([source](../../../../../../../src/learnloop/db/stores/provenance_records.py), line 49) — What a writer read (see the module doc).
  - `of(cls, *, answers: Mapping[str, Any] | Iterable[tuple[str, Any]]=(), items: Iterable[Any]=(), solution_items: Iterable[Any]=(), topics: Iterable[Any]=(), sources: Iterable[Any]=(), questions: Mapping[str, Any] | Iterable[tuple[str, Any]]=()) -> Inputs` (line 62; public)
  - `union(self, other: Inputs) -> Inputs` (line 95; public)
  - `empty(self) -> bool` (line 113; public)
  - `as_json(self) -> dict[str, Any]` (line 117; public)
  - `from_json(cls, value: Any) -> Inputs` (line 128; public)
- `class WriteRecord` ([source](../../../../../../../src/learnloop/db/stores/provenance_records.py), line 143) — A writer's closed record: its inputs, whether it could account for everything it read (``complete``; ``missing`` names what it could not), and the derived texts whose records were folded in (``derived_from``).
  - `incomplete(cls, reason: str, *, inputs: Inputs | None=None) -> WriteRecord` (line 154; public)
  - `join(self, *others: WriteRecord) -> WriteRecord` (line 157; public)
  - `with_inputs(self, inputs: Inputs) -> WriteRecord` (line 168; public)
  - `as_json(self) -> dict[str, Any]` (line 171; public) — A JSON form (a job's progress keeps a record across retries).
  - `from_json(cls, value: Any) -> WriteRecord` (line 178; public)
  - `as_row(self) -> dict[str, Any]` (line 192; public)
- `class StoredRecord` ([source](../../../../../../../src/learnloop/db/stores/provenance_records.py), line 202) — A text's provenance as stored: the union of every row written for it, and the hash of the text the LATEST row covers.
- `class CaptureIntegrityError(RuntimeError)` ([source](../../../../../../../src/learnloop/db/stores/provenance_records.py), line 212) — Recorded evidence is missing or inconsistent; only a live repair may replace it.
- `class ProvenanceWriteInReplay(CaptureIntegrityError)` ([source](../../../../../../../src/learnloop/db/stores/provenance_records.py), line 216) — A rebuild at the capture tag reached a write of input provenance: replay reproduces what live recorded and never records a model input itself, so the missing record needs a live repair, not a backfill.
- `no_provenance_writes(active: bool=True) -> Iterator[None]` ([source](../../../../../../../src/learnloop/db/stores/provenance_records.py), line 225) — Refuse every text-write record and input capture while this is open (an ordinary rebuild at the capture tag).
- `refuse_provenance_write_in_replay(what: str) -> None` ([source](../../../../../../../src/learnloop/db/stores/provenance_records.py), line 236)
- `class CapturedWriteRecord(WriteRecord)` ([source](../../../../../../../src/learnloop/db/stores/provenance_records.py), line 242) — A live producer's reference and ownership check, consumed at insertion.

### Module constants

- `_NO_PROVENANCE_WRITES` ([src/learnloop/db/stores/provenance_records.py](../../../../../../../src/learnloop/db/stores/provenance_records.py), line 221)

## Internal implementation anchors

- `_contracts(values: Iterable[Any]) -> tuple[str | None, ...]` ([source](../../../../../../../src/learnloop/db/stores/provenance_records.py), line 15)
- `_source_key(ref: Mapping[str, Any]) -> str` ([source](../../../../../../../src/learnloop/db/stores/provenance_records.py), line 20)
- `_decode(row: Mapping[str, Any]) -> WriteRecord` ([source](../../../../../../../src/learnloop/db/stores/provenance_records.py), line 249)

## Who imports or calls it

> [!note] Static evidence boundary
> “Calls” below means a direct call through a statically imported name that the AST can resolve. Registry, entry-point, reflection, and string-based dispatch can add runtime consumers.

- [[Reference/Modules/learnloop/db/stores/input_captures|learnloop.db.stores.input_captures]] — imports `CaptureIntegrityError`, `Inputs`, `WriteRecord`, `_decode`, `refuse_provenance_write_in_replay`; statically calls `CaptureIntegrityError`, `WriteRecord`, `_decode`, `refuse_provenance_write_in_replay`
- [[Reference/Modules/learnloop/db/stores/write_provenance|learnloop.db.stores.write_provenance]] — imports `CaptureIntegrityError`, `CapturedWriteRecord`, `Inputs`, `ProvenanceWriteInReplay`, `Ref`, `StoredRecord`, `WriteRecord`, `_contracts`, `_decode`, `_source_key`, `no_provenance_writes`, `refuse_provenance_write_in_replay`, `source_ref`; statically calls `CapturedWriteRecord`, `Inputs`, `StoredRecord`, `WriteRecord`, `_decode`, `refuse_provenance_write_in_replay`

## Dependencies

### LearnLoop dependencies

No internal Python dependency was found by static analysis.

### Platform and third-party dependencies

- Standard library: `__future__`, `collections`, `contextlib`, `contextvars`, `dataclasses`, `json`, `typing`
- Third party: none imported directly

## Larger workflow participation

Use this module in context through:

- [[Inspect Persistent State]]
- [[Doctor Migrations and Recovery]]

Static participation evidence comes from [[Reference/Modules/learnloop/db/stores/input_captures|learnloop.db.stores.input_captures]], [[Reference/Modules/learnloop/db/stores/write_provenance|learnloop.db.stores.write_provenance]].

The workflow notes own end-to-end sequencing; this reference owns only the module-level source map, contracts, and change surface.

## Tests that define behavior

No test imports this module directly. These tests exercise a direct production consumer:

- [tests/identity_pins_helpers.py](../../../../../../../tests/identity_pins_helpers.py) — imports consumer [[Reference/Modules/learnloop/db/stores/input_captures|learnloop.db.stores.input_captures]]
- [tests/test_capture_copies.py](../../../../../../../tests/test_capture_copies.py) — imports consumer [[Reference/Modules/learnloop/db/stores/input_captures|learnloop.db.stores.input_captures]]
- [tests/test_capture_payload_states.py](../../../../../../../tests/test_capture_payload_states.py) — imports consumer [[Reference/Modules/learnloop/db/stores/input_captures|learnloop.db.stores.input_captures]]
- [tests/test_capture_tag_activation.py](../../../../../../../tests/test_capture_tag_activation.py) — imports consumer [[Reference/Modules/learnloop/db/stores/input_captures|learnloop.db.stores.input_captures]]
- [tests/test_capture_transport.py](../../../../../../../tests/test_capture_transport.py) — imports consumer [[Reference/Modules/learnloop/db/stores/input_captures|learnloop.db.stores.input_captures]]
- [tests/test_gap_drafter_capture.py](../../../../../../../tests/test_gap_drafter_capture.py) — imports consumer [[Reference/Modules/learnloop/db/stores/input_captures|learnloop.db.stores.input_captures]]
- [tests/test_gap_reader_capture.py](../../../../../../../tests/test_gap_reader_capture.py) — imports consumer [[Reference/Modules/learnloop/db/stores/input_captures|learnloop.db.stores.input_captures]]
- [tests/test_grading_capture.py](../../../../../../../tests/test_grading_capture.py) — imports consumer [[Reference/Modules/learnloop/db/stores/input_captures|learnloop.db.stores.input_captures]]
- [tests/test_input_capture_context.py](../../../../../../../tests/test_input_capture_context.py) — imports consumer [[Reference/Modules/learnloop/db/stores/input_captures|learnloop.db.stores.input_captures]]
- [tests/test_input_capture_rebuild.py](../../../../../../../tests/test_input_capture_rebuild.py) — imports consumer [[Reference/Modules/learnloop/db/stores/input_captures|learnloop.db.stores.input_captures]]
- [tests/test_input_capture_store.py](../../../../../../../tests/test_input_capture_store.py) — imports consumer [[Reference/Modules/learnloop/db/stores/input_captures|learnloop.db.stores.input_captures]]
- [tests/test_legacy_capture_certification.py](../../../../../../../tests/test_legacy_capture_certification.py) — imports consumer [[Reference/Modules/learnloop/db/stores/input_captures|learnloop.db.stores.input_captures]]

## Modification guidance

- Change persistence mechanics or the owning table-family API here. Schema changes must include a migration, an explicit table role, and rebuild/compatibility review.
- Run the directly importing tests below, then the architecture/import-linter checks when imports or public ownership change.

### Regeneration and review checklist

1. Modify [src/learnloop/db/stores/provenance_records.py](../../../../../../../src/learnloop/db/stores/provenance_records.py) and its owning tests.
2. Regenerate [[Module Catalog]] so imports, symbols, source provenance, and test anchors remain current.
3. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_validate.py`.
4. If ownership or workflow behavior changed, update the linked canonical concept or workflow note—not a duplicate explanation here.
