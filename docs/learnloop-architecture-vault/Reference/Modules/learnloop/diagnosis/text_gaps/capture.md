---
title: "learnloop.diagnosis.text_gaps.capture"
type: "module-reference"
status: "current"
refactor_status: "ACTIVE"
version: "1.0.0"
source_path: "src/learnloop/diagnosis/text_gaps/capture.py"
source_paths:
  - "src/learnloop/diagnosis/text_gaps/capture.py"
generated: true
generated_at: "2026-11-02"
package: "learnloop.diagnosis.text_gaps"
layer: "domain"
concepts:
  - "Learning System"
workflows:
  - "Process Model Output"
  - "Start a Learning Cycle"
aliases:
  - "learnloop.diagnosis.text_gaps.capture module"
  - "src/learnloop/diagnosis/text_gaps/capture.py"
tags:
  - "docs/module"
  - "architecture/reference"
  - "refactor/active"
  - "layer/domain"
  - "package/learnloop-diagnosis-text-gaps"
---

# `learnloop.diagnosis.text_gaps.capture`

> [!info] Generated source reference
> Facts in this note are generated from the Python AST and repository tests, at the commit in [[Reference/_generated|Generated Reference Provenance]]. Purpose and change guidance are conservative inferences from those facts. Regenerate with `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_generate.py`; do not hand-edit generated sections.

Up: [[Reference/Modules/learnloop/diagnosis/text_gaps/_package|learnloop.diagnosis.text_gaps]] · Root: [[Module Catalog]] · Jump to [[#Public API|API]], [[#Who imports or calls it|callers]], [[#Tests that define behavior|tests]], or [[#Modification guidance|change guidance]].

## Why this module exists

`learnloop.diagnosis.text_gaps.capture` exists within [[Reference/Modules/learnloop/diagnosis/text_gaps/_package|learnloop.diagnosis.text_gaps]] to own the behavior summarized by its module contract: Gap-reader adapter for the common input boundary.

The authoritative system-level explanation remains in [[Learning System]]; this note records where this source module participates rather than restating those concepts.

^module-purpose

## Source facts

| Fact | Value |
|---|---|
| Source | [src/learnloop/diagnosis/text_gaps/capture.py](../../../../../../../src/learnloop/diagnosis/text_gaps/capture.py) |
| Source lines | 343 |
| Owning package | [[Reference/Modules/learnloop/diagnosis/text_gaps/_package|learnloop.diagnosis.text_gaps]] |
| Architecture layer | `domain` |
| Refactor status | `ACTIVE` |

## Public API

- `enabled(vault: Any) -> bool` ([source](../../../../../../../src/learnloop/diagnosis/text_gaps/capture.py), line 22)
- `class ReaderOwner` ([source](../../../../../../../src/learnloop/diagnosis/text_gaps/capture.py), line 27)
- `scope(repository, vault, text, *, owner_guard, owner_id, owner_revision, clock)` ([source](../../../../../../../src/learnloop/diagnosis/text_gaps/capture.py), line 40)
- `reader_fragments(connection: Any, text: Any) -> tuple[Fragment, ...]` ([source](../../../../../../../src/learnloop/diagnosis/text_gaps/capture.py), line 52) — Read identities alongside the source payload, before the source snapshot closes.
- `reader_request(text: Any) -> CapturedContext | None` ([source](../../../../../../../src/learnloop/diagnosis/text_gaps/capture.py), line 92)
- `validate_reference(connection, capture_id, *, owner_id, algorithm_version, purpose='learner_gap_reading')` ([source](../../../../../../../src/learnloop/diagnosis/text_gaps/capture.py), line 132)
- `validate_reading(reading)` ([source](../../../../../../../src/learnloop/diagnosis/text_gaps/capture.py), line 141)
- `repair_checkpoint(vault, text, state, checkpoint)` ([source](../../../../../../../src/learnloop/diagnosis/text_gaps/capture.py), line 149) — A refused old reading is superseded by a fresh live read, never recertified.
- `dispatch_requests(prepared)` ([source](../../../../../../../src/learnloop/diagnosis/text_gaps/capture.py), line 263)
- `draft_request(vault, text, reading, context, provenance)` ([source](../../../../../../../src/learnloop/diagnosis/text_gaps/capture.py), line 275)
- `draft_publication(created, *, root)` ([source](../../../../../../../src/learnloop/diagnosis/text_gaps/capture.py), line 326) — Keep the lease stable while publishing the checkpoint's files.

## Internal implementation anchors

- `_fragments(text, record, stamps=())` ([source](../../../../../../../src/learnloop/diagnosis/text_gaps/capture.py), line 64)
- `_draft_capture_current(ref, owner)` ([source](../../../../../../../src/learnloop/diagnosis/text_gaps/capture.py), line 201)
- `_repair_partial_publication(vault, state, checkpoint, owner)` ([source](../../../../../../../src/learnloop/diagnosis/text_gaps/capture.py), line 214) — Finish the recorded output ids, retaining uncertainty about their old inputs.

## Who imports or calls it

> [!note] Static evidence boundary
> “Calls” below means a direct call through a statically imported name that the AST can resolve. Registry, entry-point, reflection, and string-based dispatch can add runtime consumers.

- [[Reference/Modules/learnloop/diagnosis/split/jobs|learnloop.diagnosis.split.jobs]] — imports `enabled`; statically calls `enabled`
- [[Reference/Modules/learnloop/diagnosis/text_gaps/actions|learnloop.diagnosis.text_gaps.actions]] — imports `enabled`; statically calls `enabled`
- [[Reference/Modules/learnloop/diagnosis/text_gaps/judges|learnloop.diagnosis.text_gaps.judges]] — imports `dispatch_requests`, `reader_request`; statically calls `dispatch_requests`, `reader_request`
- [[Reference/Modules/learnloop/diagnosis/text_gaps/pipeline|learnloop.diagnosis.text_gaps.pipeline]] — imports `dispatch_requests`, `draft_publication`, `draft_request`, `repair_checkpoint`, `scope`, `validate_reading`, `validate_reference`; statically calls `dispatch_requests`, `draft_publication`, `draft_request`, `repair_checkpoint`, `scope`, `validate_reading`, `validate_reference`
- [[Reference/Modules/learnloop/diagnosis/text_gaps/sources|learnloop.diagnosis.text_gaps.sources]] — imports `enabled`, `reader_fragments`; statically calls `enabled`, `reader_fragments`

## Dependencies

### LearnLoop dependencies

- [[Reference/Modules/learnloop/clock|learnloop.clock]] — imports `utc_now_iso`; calls `utc_now_iso`
- [[Reference/Modules/learnloop/db/stores/input_captures|learnloop.db.stores.input_captures]] — imports `CaptureIntegrityError`, `canonical`, `dependency_graph`, `digest`, `get`, `require`; calls `CaptureIntegrityError`, `canonical`, `dependency_graph`, `digest`, `get`, `require`
- [[Reference/Modules/learnloop/db/stores/write_provenance|learnloop.db.stores.write_provenance]] — imports `WriteRecord`, `grading_marks`; calls `WriteRecord`, `grading_marks`
- [[Reference/Modules/learnloop/diagnosis/text_gaps/contract|learnloop.diagnosis.text_gaps.contract]] — imports `DRAFT_PROMPT_VERSION`, `DRAFT_PURPOSE`
- [[Reference/Modules/learnloop/diagnosis/text_gaps/judges|learnloop.diagnosis.text_gaps.judges]] — imports `draft_prompt`, `reader_prompt`, `reader_version`; calls `draft_prompt`, `reader_prompt`, `reader_version`
- [[Reference/Modules/learnloop/diagnosis/text_gaps/provenance|learnloop.diagnosis.text_gaps.provenance]] — imports `text_record`; calls `text_record`
- [[Reference/Modules/learnloop/input_capture|learnloop.input_capture]] — imports `CapturedContext`, `Fragment`, `IdentityFragment`, `NamedFragment`, `capture_context`, `capture_requests`, `module`; calls `Fragment`, `IdentityFragment`, `NamedFragment`, `capture_context`, `capture_requests`, `enabled`
- [[Reference/Modules/learnloop/vault_lock|learnloop.vault_lock]] — imports `vault_mutation_lock`; calls `vault_mutation_lock`

### Platform and third-party dependencies

- Standard library: `__future__`, `contextlib`, `contextvars`, `dataclasses`, `json`, `typing`
- Third party: none imported directly

## Larger workflow participation

Use this module in context through:

- [[Process Model Output]]
- [[Start a Learning Cycle]]

Static participation evidence comes from [[Reference/Modules/learnloop/diagnosis/split/jobs|learnloop.diagnosis.split.jobs]], [[Reference/Modules/learnloop/diagnosis/text_gaps/actions|learnloop.diagnosis.text_gaps.actions]], [[Reference/Modules/learnloop/diagnosis/text_gaps/judges|learnloop.diagnosis.text_gaps.judges]], [[Reference/Modules/learnloop/diagnosis/text_gaps/pipeline|learnloop.diagnosis.text_gaps.pipeline]], [[Reference/Modules/learnloop/diagnosis/text_gaps/sources|learnloop.diagnosis.text_gaps.sources]].

The workflow notes own end-to-end sequencing; this reference owns only the module-level source map, contracts, and change surface.

## Tests that define behavior

- [tests/test_gap_drafter_capture.py](../../../../../../../tests/test_gap_drafter_capture.py) — direct import
  - `test_predecessor_draft_keeps_checkpoint_shape_without_capture`
- [tests/test_gap_reader_capture.py](../../../../../../../tests/test_gap_reader_capture.py) — direct import
  - `test_predecessor_worker_does_not_capture_or_change_checkpoint_shape`

## Modification guidance

- Change capture policy here when diagnosis owns the invariant; expose cross-domain use through public names and avoid new private or function-local dependency edges.
- Run the directly importing tests below, then the architecture/import-linter checks when imports or public ownership change.

### Regeneration and review checklist

1. Modify [src/learnloop/diagnosis/text_gaps/capture.py](../../../../../../../src/learnloop/diagnosis/text_gaps/capture.py) and its owning tests.
2. Regenerate [[Module Catalog]] so imports, symbols, source provenance, and test anchors remain current.
3. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_validate.py`.
4. If ownership or workflow behavior changed, update the linked canonical concept or workflow note—not a duplicate explanation here.
