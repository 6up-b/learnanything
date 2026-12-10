---
title: "learnloop.db.evidence_order"
type: "module-reference"
status: "current"
refactor_status: "ACTIVE"
version: "1.0.0"
source_path: "src/learnloop/db/evidence_order.py"
source_paths:
  - "src/learnloop/db/evidence_order.py"
generated: true
generated_at: "2026-11-02"
package: "learnloop.db"
layer: "infrastructure"
concepts:
  - "State and Persistence"
  - "Architecture Overview"
workflows:
  - "Process Model Output"
  - "Inspect Persistent State"
aliases:
  - "learnloop.db.evidence_order module"
  - "src/learnloop/db/evidence_order.py"
tags:
  - "docs/module"
  - "architecture/reference"
  - "refactor/active"
  - "layer/infrastructure"
  - "package/learnloop-db"
---

# `learnloop.db.evidence_order`

> [!info] Generated source reference
> Facts in this note are generated from the Python AST and repository tests, at the commit in [[Reference/_generated|Generated Reference Provenance]]. Purpose and change guidance are conservative inferences from those facts. Regenerate with `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_generate.py`; do not hand-edit generated sections.

Up: [[Reference/Modules/learnloop/db/_package|learnloop.db]] · Root: [[Module Catalog]] · Jump to [[#Public API|API]], [[#Who imports or calls it|callers]], [[#Tests that define behavior|tests]], or [[#Modification guidance|change guidance]].

## Why this module exists

`learnloop.db.evidence_order` exists within [[Reference/Modules/learnloop/db/_package|learnloop.db]] to own the behavior summarized by its module contract: The one evidence order: a place for every exposure row a later decision compares with a submission.

The authoritative system-level explanation remains in [[State and Persistence]], [[Architecture Overview]]; this note records where this source module participates rather than restating those concepts.

^module-purpose

## Source facts

| Fact | Value |
|---|---|
| Source | [src/learnloop/db/evidence_order.py](../../../../../../src/learnloop/db/evidence_order.py) |
| Source lines | 61 |
| Owning package | [[Reference/Modules/learnloop/db/_package|learnloop.db]] |
| Architecture layer | `infrastructure` |
| Refactor status | `ACTIVE` |

## Public API

- `cutoff(connection: sqlite3.Connection) -> int` ([source](../../../../../../src/learnloop/db/evidence_order.py), line 46) — The largest place used so far, read on ``connection`` (inside the caller's write transaction, so that nothing can take a place between this read and the caller's commit).
- `hide(row: Row) -> Row` ([source](../../../../../../src/learnloop/db/evidence_order.py), line 53) — ``row`` without its place, for a reader that selects every column of an ordered table: what it returns stays exactly what it returned before the order existed.

### Module constants

- `COLUMN` ([src/learnloop/db/evidence_order.py](../../../../../../src/learnloop/db/evidence_order.py), line 29)
- `ORDERED_TABLES` ([src/learnloop/db/evidence_order.py](../../../../../../src/learnloop/db/evidence_order.py), line 31)
- `_LOOKUPS` ([src/learnloop/db/evidence_order.py](../../../../../../src/learnloop/db/evidence_order.py), line 33)
- `CUTOFF` ([src/learnloop/db/evidence_order.py](../../../../../../src/learnloop/db/evidence_order.py), line 39)
- `NEXT` ([src/learnloop/db/evidence_order.py](../../../../../../src/learnloop/db/evidence_order.py), line 41)

### Explicit exports

`__all__` declares:

- `COLUMN`
- `CUTOFF`
- `NEXT`
- `ORDERED_TABLES`
- `cutoff`
- `hide`

## Internal implementation anchors

No private top-level function or class definition is declared in this file.

## Who imports or calls it

> [!note] Static evidence boundary
> “Calls” below means a direct call through a statically imported name that the AST can resolve. Registry, entry-point, reflection, and string-based dispatch can add runtime consumers.

- [[Reference/Modules/learnloop/adaptive_difficulty/material_view|learnloop.adaptive_difficulty.material_view]] — imports `module`; statically calls `hide`
- [[Reference/Modules/learnloop/attempts/evidence_capture|learnloop.attempts.evidence_capture]] — imports `module`; statically calls `cutoff`
- [[Reference/Modules/learnloop/attempts/facts|learnloop.attempts.facts]] — imports `module`; statically calls `hide`
- [[Reference/Modules/learnloop/data_capture/reading_exposures|learnloop.data_capture.reading_exposures]] — imports `module`; statically calls `hide`
- [[Reference/Modules/learnloop/db/stores/lessons|learnloop.db.stores.lessons]] — imports `module`; statically calls `hide`
- [[Reference/Modules/learnloop/db/stores/questions|learnloop.db.stores.questions]] — imports `module`; statically calls `hide`
- [[Reference/Modules/learnloop/db/stores/reader|learnloop.db.stores.reader]] — imports `module`; statically calls `hide`
- [[Reference/Modules/learnloop/db/stores/reveal_verdicts|learnloop.db.stores.reveal_verdicts]] — imports `module`; statically calls `hide`

### Repository tooling consumers

- [scripts/reveal_stored_collect.py](../../../../../../scripts/reveal_stored_collect.py); calls `hide`

## Dependencies

### LearnLoop dependencies

No internal Python dependency was found by static analysis.

### Platform and third-party dependencies

- Standard library: `__future__`, `collections`, `sqlite3`, `typing`
- Third party: none imported directly

## Larger workflow participation

Use this module in context through:

- [[Process Model Output]]
- [[Inspect Persistent State]]

Static participation evidence comes from [[Reference/Modules/learnloop/adaptive_difficulty/material_view|learnloop.adaptive_difficulty.material_view]], [[Reference/Modules/learnloop/attempts/evidence_capture|learnloop.attempts.evidence_capture]], [[Reference/Modules/learnloop/attempts/facts|learnloop.attempts.facts]], [[Reference/Modules/learnloop/data_capture/reading_exposures|learnloop.data_capture.reading_exposures]], [[Reference/Modules/learnloop/db/stores/lessons|learnloop.db.stores.lessons]] and 3 more.

The workflow notes own end-to-end sequencing; this reference owns only the module-level source map, contracts, and change surface.

## Tests that define behavior

- [tests/evidence_shadow_helpers.py](../../../../../../tests/evidence_shadow_helpers.py) — direct import
- [tests/lesson_steps_ls6b_helpers.py](../../../../../../tests/lesson_steps_ls6b_helpers.py) — direct import
- [tests/test_lesson_steps_ls6b_inertness.py](../../../../../../tests/test_lesson_steps_ls6b_inertness.py) — direct import
  - `test_an_interrupt_inside_the_capture_leaves_the_whole_answer_as_the_stub_does`
  - `test_the_proof_detects_a_capture_that_writes_an_existing_table`
- [tests/test_lesson_steps_ls6b_order.py](../../../../../../tests/test_lesson_steps_ls6b_order.py) — direct import
  - `test_a_display_committed_by_another_process_during_a_capture_lands_wholly_after_it`
  - `test_each_of_the_six_lookups_is_an_index_read_over_a_large_unplaced_population`
  - `test_every_store_places_its_row_on_any_connection_inside_a_transaction_or_alone`

## Modification guidance

- Change persistence mechanics or the owning table-family API here. Schema changes must include a migration, an explicit table role, and rebuild/compatibility review.
- Run the directly importing tests below, then the architecture/import-linter checks when imports or public ownership change.
- Treat `__all__` as an intentional compatibility surface and update consumers and documentation when it changes.

### Regeneration and review checklist

1. Modify [src/learnloop/db/evidence_order.py](../../../../../../src/learnloop/db/evidence_order.py) and its owning tests.
2. Regenerate [[Module Catalog]] so imports, symbols, source provenance, and test anchors remain current.
3. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_validate.py`.
4. If ownership or workflow behavior changed, update the linked canonical concept or workflow note—not a duplicate explanation here.
