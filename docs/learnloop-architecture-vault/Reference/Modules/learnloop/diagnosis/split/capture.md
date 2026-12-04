---
title: "learnloop.diagnosis.split.capture"
type: "module-reference"
status: "current"
refactor_status: "ACTIVE"
version: "1.0.0"
source_path: "src/learnloop/diagnosis/split/capture.py"
source_paths:
  - "src/learnloop/diagnosis/split/capture.py"
generated: true
generated_at: "2026-11-02"
package: "learnloop.diagnosis.split"
layer: "domain"
concepts:
  - "Learning System"
workflows:
  - "Process Model Output"
  - "Start a Learning Cycle"
aliases:
  - "learnloop.diagnosis.split.capture module"
  - "src/learnloop/diagnosis/split/capture.py"
tags:
  - "docs/module"
  - "architecture/reference"
  - "refactor/active"
  - "layer/domain"
  - "package/learnloop-diagnosis-split"
---

# `learnloop.diagnosis.split.capture`

> [!info] Generated source reference
> Facts in this note are generated from the Python AST and repository tests, at the commit in [[Reference/_generated|Generated Reference Provenance]]. Purpose and change guidance are conservative inferences from those facts. Regenerate with `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_generate.py`; do not hand-edit generated sections.

Up: [[Reference/Modules/learnloop/diagnosis/split/_package|learnloop.diagnosis.split]] · Root: [[Module Catalog]] · Jump to [[#Public API|API]], [[#Who imports or calls it|callers]], [[#Tests that define behavior|tests]], or [[#Modification guidance|change guidance]].

## Why this module exists

`learnloop.diagnosis.split.capture` exists within [[Reference/Modules/learnloop/diagnosis/split/_package|learnloop.diagnosis.split]] to own the behavior summarized by its module contract: Prepared inline and exported diagnosis inputs, owned by their live job.

The authoritative system-level explanation remains in [[Learning System]]; this note records where this source module participates rather than restating those concepts.

^module-purpose

## Source facts

| Fact | Value |
|---|---|
| Source | [src/learnloop/diagnosis/split/capture.py](../../../../../../../src/learnloop/diagnosis/split/capture.py) |
| Source lines | 129 |
| Owning package | [[Reference/Modules/learnloop/diagnosis/split/_package|learnloop.diagnosis.split]] |
| Architecture layer | `domain` |
| Refactor status | `ACTIVE` |

## Public API

- `class DiagnosisOwner` ([source](../../../../../../../src/learnloop/diagnosis/split/capture.py), line 17)
  - `freeze(self, *, purpose, read, render, prompt_version, cutoff)` (line 25; public)
- `prepare(owner, store, assembled, manifest=None)` ([source](../../../../../../../src/learnloop/diagnosis/split/capture.py), line 35)
- `selection(manifest, opened, capture_id)` ([source](../../../../../../../src/learnloop/diagnosis/split/capture.py), line 72)
- `validate(connection, capture_id, selections, *, owner_id, algorithm_version)` ([source](../../../../../../../src/learnloop/diagnosis/split/capture.py), line 80)
- `restore(owner, saved, payload)` ([source](../../../../../../../src/learnloop/diagnosis/split/capture.py), line 94)
- `checkpoint(owner, result)` ([source](../../../../../../../src/learnloop/diagnosis/split/capture.py), line 122)

## Internal implementation anchors

No private top-level function or class definition is declared in this file.

## Who imports or calls it

> [!note] Static evidence boundary
> “Calls” below means a direct call through a statically imported name that the AST can resolve. Registry, entry-point, reflection, and string-based dispatch can add runtime consumers.

- [[Reference/Modules/learnloop/diagnosis/offline_review/runner|learnloop.diagnosis.offline_review.runner]] — imports `DiagnosisOwner`, `validate`; statically calls `DiagnosisOwner`, `validate`
- [[Reference/Modules/learnloop/diagnosis/split/diagnoser|learnloop.diagnosis.split.diagnoser]] — imports `prepare`, `selection`; statically calls `prepare`, `selection`
- [[Reference/Modules/learnloop/diagnosis/split/jobs|learnloop.diagnosis.split.jobs]] — imports `DiagnosisOwner`, `checkpoint`, `restore`, `validate`; statically calls `DiagnosisOwner`, `checkpoint`, `restore`, `validate`

## Dependencies

### LearnLoop dependencies

- [[Reference/Modules/learnloop/clock|learnloop.clock]] — imports `utc_now_iso`; calls `utc_now_iso`
- [[Reference/Modules/learnloop/db/stores/input_captures|learnloop.db.stores.input_captures]] — imports `CaptureIntegrityError`, `canonical`, `digest`, `get`, `require`, `resolve_references`; calls `CaptureIntegrityError`, `canonical`, `digest`, `get`, `require`, `resolve_references`
- [[Reference/Modules/learnloop/db/stores/write_provenance|learnloop.db.stores.write_provenance]] — imports `WriteRecord`
- [[Reference/Modules/learnloop/diagnosis/split/contract|learnloop.diagnosis.split.contract]] — imports `diagnosis_prompt`, `diagnosis_prompt_version`; calls `diagnosis_prompt`, `diagnosis_prompt_version`
- [[Reference/Modules/learnloop/diagnosis/split/diagnoser|learnloop.diagnosis.split.diagnoser]] — imports `DiagnosisOutcome`; calls `DiagnosisOutcome`
- [[Reference/Modules/learnloop/diagnosis/split/provenance|learnloop.diagnosis.split.provenance]] — imports `SNAPSHOT_OUTSIDE`, `SNAPSHOT_UNREPORTED`, `diagnosis_record`, `served_entries`; calls `diagnosis_record`, `served_entries`
- [[Reference/Modules/learnloop/input_capture|learnloop.input_capture]] — imports `Fragment`, `NamedFragment`, `capture_context`; calls `Fragment`, `NamedFragment`, `capture_context`

### Platform and third-party dependencies

- Standard library: `dataclasses`, `typing`
- Third party: none imported directly

## Larger workflow participation

Use this module in context through:

- [[Process Model Output]]
- [[Start a Learning Cycle]]

Static participation evidence comes from [[Reference/Modules/learnloop/diagnosis/offline_review/runner|learnloop.diagnosis.offline_review.runner]], [[Reference/Modules/learnloop/diagnosis/split/diagnoser|learnloop.diagnosis.split.diagnoser]], [[Reference/Modules/learnloop/diagnosis/split/jobs|learnloop.diagnosis.split.jobs]].

The workflow notes own end-to-end sequencing; this reference owns only the module-level source map, contracts, and change surface.

## Tests that define behavior

- [tests/test_split_diagnosis_capture.py](../../../../../../../tests/test_split_diagnosis_capture.py) — direct import
  - `test_nested_producer_race_is_frozen_or_explicitly_incomplete`

## Modification guidance

- Change capture policy here when diagnosis owns the invariant; expose cross-domain use through public names and avoid new private or function-local dependency edges.
- Run the directly importing tests below, then the architecture/import-linter checks when imports or public ownership change.

### Regeneration and review checklist

1. Modify [src/learnloop/diagnosis/split/capture.py](../../../../../../../src/learnloop/diagnosis/split/capture.py) and its owning tests.
2. Regenerate [[Module Catalog]] so imports, symbols, source provenance, and test anchors remain current.
3. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_validate.py`.
4. If ownership or workflow behavior changed, update the linked canonical concept or workflow note—not a duplicate explanation here.
