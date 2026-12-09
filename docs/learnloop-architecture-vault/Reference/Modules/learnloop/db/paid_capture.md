---
title: "learnloop.db.paid_capture"
type: "module-reference"
status: "current"
refactor_status: "ACTIVE"
version: "1.0.0"
source_path: "src/learnloop/db/paid_capture.py"
source_paths:
  - "src/learnloop/db/paid_capture.py"
generated: true
generated_at: "2026-11-02"
package: "learnloop.db"
layer: "infrastructure"
concepts:
  - "State and Persistence"
  - "Architecture Overview"
workflows:
  - "Inspect Persistent State"
  - "Doctor Migrations and Recovery"
aliases:
  - "learnloop.db.paid_capture module"
  - "src/learnloop/db/paid_capture.py"
tags:
  - "docs/module"
  - "architecture/reference"
  - "refactor/active"
  - "layer/infrastructure"
  - "package/learnloop-db"
---

# `learnloop.db.paid_capture`

> [!info] Generated source reference
> Facts in this note are generated from the Python AST and repository tests, at the commit in [[Reference/_generated|Generated Reference Provenance]]. Purpose and change guidance are conservative inferences from those facts. Regenerate with `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_generate.py`; do not hand-edit generated sections.

Up: [[Reference/Modules/learnloop/db/_package|learnloop.db]] · Root: [[Module Catalog]] · Jump to [[#Public API|API]], [[#Who imports or calls it|callers]], [[#Tests that define behavior|tests]], or [[#Modification guidance|change guidance]].

## Why this module exists

`learnloop.db.paid_capture` exists within [[Reference/Modules/learnloop/db/_package|learnloop.db]] to own the behavior summarized by its module contract: The hand-off of a paid answer's capture from the model-call layer to the receipt store (lesson steps spec §8.1).

The authoritative system-level explanation remains in [[State and Persistence]], [[Architecture Overview]]; this note records where this source module participates rather than restating those concepts.

^module-purpose

## Source facts

| Fact | Value |
|---|---|
| Source | [src/learnloop/db/paid_capture.py](../../../../../../src/learnloop/db/paid_capture.py) |
| Source lines | 49 |
| Owning package | [[Reference/Modules/learnloop/db/_package|learnloop.db]] |
| Architecture layer | `infrastructure` |
| Refactor status | `ACTIVE` |

## Public API

- `class ResultNotSaved(BaseException)` ([source](../../../../../../src/learnloop/db/paid_capture.py), line 21) — A paid answer came back but its capture (the answer stored restorably in the transaction that finishes its receipt, ``learnloop.db.stores.model_calls.PaidCapture``) could not commit within its window.
- `finishing(capture: Any) -> Iterator[None]` ([source](../../../../../../src/learnloop/db/paid_capture.py), line 32) — A receipt is being finished with ``capture`` (None: an ordinary finish).
- `capture_in_finish() -> Any` ([source](../../../../../../src/learnloop/db/paid_capture.py), line 42) — The capture of the receipt being finished now, for a receipt store's finish to commit in its own transaction (None for every other finish).

### Explicit exports

`__all__` declares:

- `ResultNotSaved`
- `capture_in_finish`
- `finishing`

## Internal implementation anchors

No private top-level function or class definition is declared in this file.

## Who imports or calls it

> [!note] Static evidence boundary
> “Calls” below means a direct call through a statically imported name that the AST can resolve. Registry, entry-point, reflection, and string-based dispatch can add runtime consumers.

- [[Reference/Modules/learnloop/ai/errors|learnloop.ai.errors]] — imports `ResultNotSaved`
- [[Reference/Modules/learnloop/ai/execution|learnloop.ai.execution]] — imports `finishing`; statically calls `finishing`
- [[Reference/Modules/learnloop/db/stores/model_calls|learnloop.db.stores.model_calls]] — imports `ResultNotSaved`, `capture_in_finish`; statically calls `ResultNotSaved`, `capture_in_finish`

## Dependencies

### LearnLoop dependencies

No internal Python dependency was found by static analysis.

### Platform and third-party dependencies

- Standard library: `__future__`, `collections`, `contextlib`, `contextvars`, `typing`
- Third party: none imported directly

## Larger workflow participation

Use this module in context through:

- [[Inspect Persistent State]]
- [[Doctor Migrations and Recovery]]

Static participation evidence comes from [[Reference/Modules/learnloop/ai/errors|learnloop.ai.errors]], [[Reference/Modules/learnloop/ai/execution|learnloop.ai.execution]], [[Reference/Modules/learnloop/db/stores/model_calls|learnloop.db.stores.model_calls]].

The workflow notes own end-to-end sequencing; this reference owns only the module-level source map, contracts, and change surface.

## Tests that define behavior

No test imports this module directly. These tests exercise a direct production consumer:

- [tests/approach_map_fakes.py](../../../../../../tests/approach_map_fakes.py) — imports consumer [[Reference/Modules/learnloop/ai/errors|learnloop.ai.errors]]
- [tests/concept_animation_service_helpers.py](../../../../../../tests/concept_animation_service_helpers.py) — imports consumer [[Reference/Modules/learnloop/ai/errors|learnloop.ai.errors]]
- [tests/contamination_report_helpers.py](../../../../../../tests/contamination_report_helpers.py) — imports consumer [[Reference/Modules/learnloop/ai/errors|learnloop.ai.errors]]
- [tests/diagnosis_fakes.py](../../../../../../tests/diagnosis_fakes.py) — imports consumer [[Reference/Modules/learnloop/ai/errors|learnloop.ai.errors]]
- [tests/embedding_fakes.py](../../../../../../tests/embedding_fakes.py) — imports consumer [[Reference/Modules/learnloop/ai/errors|learnloop.ai.errors]]
- [tests/facet_identity_fakes.py](../../../../../../tests/facet_identity_fakes.py) — imports consumer [[Reference/Modules/learnloop/ai/errors|learnloop.ai.errors]]
- [tests/http_provider_double.py](../../../../../../tests/http_provider_double.py) — imports consumer [[Reference/Modules/learnloop/ai/errors|learnloop.ai.errors]]
- [tests/library_ask_fixtures.py](../../../../../../tests/library_ask_fixtures.py) — imports consumer [[Reference/Modules/learnloop/ai/errors|learnloop.ai.errors]]
- [tests/passage_cue_fakes.py](../../../../../../tests/passage_cue_fakes.py) — imports consumer [[Reference/Modules/learnloop/ai/errors|learnloop.ai.errors]]
- [tests/practice_index_fakes.py](../../../../../../tests/practice_index_fakes.py) — imports consumer [[Reference/Modules/learnloop/ai/errors|learnloop.ai.errors]]
- [tests/section_question_parts_helpers.py](../../../../../../tests/section_question_parts_helpers.py) — imports consumer [[Reference/Modules/learnloop/ai/errors|learnloop.ai.errors]]
- [tests/source_retrieval_fakes.py](../../../../../../tests/source_retrieval_fakes.py) — imports consumer [[Reference/Modules/learnloop/ai/errors|learnloop.ai.errors]]

## Modification guidance

- Change persistence mechanics or the owning table-family API here. Schema changes must include a migration, an explicit table role, and rebuild/compatibility review.
- Run the directly importing tests below, then the architecture/import-linter checks when imports or public ownership change.
- Treat `__all__` as an intentional compatibility surface and update consumers and documentation when it changes.

### Regeneration and review checklist

1. Modify [src/learnloop/db/paid_capture.py](../../../../../../src/learnloop/db/paid_capture.py) and its owning tests.
2. Regenerate [[Module Catalog]] so imports, symbols, source provenance, and test anchors remain current.
3. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_validate.py`.
4. If ownership or workflow behavior changed, update the linked canonical concept or workflow note—not a duplicate explanation here.
