---
title: "learnloop.db.stores.cold_submissions"
type: "module-reference"
status: "current"
refactor_status: "ACTIVE"
version: "1.0.0"
source_path: "src/learnloop/db/stores/cold_submissions.py"
source_paths:
  - "src/learnloop/db/stores/cold_submissions.py"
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
  - "learnloop.db.stores.cold_submissions module"
  - "src/learnloop/db/stores/cold_submissions.py"
tags:
  - "docs/module"
  - "architecture/reference"
  - "refactor/active"
  - "layer/infrastructure"
  - "package/learnloop-db-stores"
---

# `learnloop.db.stores.cold_submissions`

> [!info] Generated source reference
> Facts in this note are generated from the Python AST and repository tests, at the commit in [[Reference/_generated|Generated Reference Provenance]]. Purpose and change guidance are conservative inferences from those facts. Regenerate with `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_generate.py`; do not hand-edit generated sections.

Up: [[Reference/Modules/learnloop/db/stores/_package|learnloop.db.stores]] · Root: [[Module Catalog]] · Jump to [[#Public API|API]], [[#Who imports or calls it|callers]], [[#Tests that define behavior|tests]], or [[#Modification guidance|change guidance]].

## Why this module exists

`learnloop.db.stores.cold_submissions` exists within [[Reference/Modules/learnloop/db/stores/_package|learnloop.db.stores]] to own the behavior summarized by its module contract: Persistence of the record of cold submissions (migration 284): the admissions a live grading door writes before grading and the one disposition of each.

The authoritative system-level explanation remains in [[State and Persistence]], [[Architecture Overview]]; this note records where this source module participates rather than restating those concepts.

^module-purpose

## Source facts

| Fact | Value |
|---|---|
| Source | [src/learnloop/db/stores/cold_submissions.py](../../../../../../../src/learnloop/db/stores/cold_submissions.py) |
| Source lines | 69 |
| Owning package | [[Reference/Modules/learnloop/db/stores/_package|learnloop.db.stores]] |
| Architecture layer | `infrastructure` |
| Refactor status | `ACTIVE` |

## Public API

- `insert_admission(connection: sqlite3.Connection, *, submission_id: str, payload_hash: str, practice_item_id: str, measurement_key: str, door: str, decision: str, refusal_reason: str | None, refusal_reveal_ids: Iterable[str], seen_reveal_ids: Iterable[str], seen_check_ids: Iterable[str], door_primed: bool, door_auto_primed: bool, door_exposed: bool, reveal_watermark: int | None, admitted_at: str, evidence_submission_id: str | None=None) -> tuple[dict[str, Any], bool]` ([source](../../../../../../../src/learnloop/db/stores/cold_submissions.py), line 18) — The admission of one submission's words for one measurement, and whether this call wrote it.
- `has_disposition(connection: sqlite3.Connection, admission_id: str) -> bool` ([source](../../../../../../../src/learnloop/db/stores/cold_submissions.py), line 51)
- `insert_disposition(connection: sqlite3.Connection, *, admission_id: str, disposition: str, attempt_id: str | None, refusal_reason: str | None, late_reveal_ids: Iterable[str], late_check_ids: Iterable[str], late_decisive: bool, decided_at: str) -> bool` ([source](../../../../../../../src/learnloop/db/stores/cold_submissions.py), line 56) — The admission's disposition; False when it has one already (the first stands).

### Module constants

- `ADMISSIONS` ([src/learnloop/db/stores/cold_submissions.py](../../../../../../../src/learnloop/db/stores/cold_submissions.py), line 13)
- `DISPOSITIONS` ([src/learnloop/db/stores/cold_submissions.py](../../../../../../../src/learnloop/db/stores/cold_submissions.py), line 14)
- `_JSON` ([src/learnloop/db/stores/cold_submissions.py](../../../../../../../src/learnloop/db/stores/cold_submissions.py), line 15)

### Explicit exports

`__all__` declares:

- `ADMISSIONS`
- `DISPOSITIONS`
- `has_disposition`
- `insert_admission`
- `insert_disposition`

## Internal implementation anchors

No private top-level function or class definition is declared in this file.

## Who imports or calls it

> [!note] Static evidence boundary
> “Calls” below means a direct call through a statically imported name that the AST can resolve. Registry, entry-point, reflection, and string-based dispatch can add runtime consumers.

- [[Reference/Modules/learnloop/attempts/cold_outcomes|learnloop.attempts.cold_outcomes]] — imports `module`; statically calls `has_disposition`, `insert_admission`, `insert_disposition`

## Dependencies

### LearnLoop dependencies

- [[Reference/Modules/learnloop/ids|learnloop.ids]] — imports `new_ulid`; calls `new_ulid`

### Platform and third-party dependencies

- Standard library: `__future__`, `collections`, `json`, `sqlite3`, `typing`
- Third party: none imported directly

## Larger workflow participation

Use this module in context through:

- [[Inspect Persistent State]]
- [[Doctor Migrations and Recovery]]

Static participation evidence comes from [[Reference/Modules/learnloop/attempts/cold_outcomes|learnloop.attempts.cold_outcomes]].

The workflow notes own end-to-end sequencing; this reference owns only the module-level source map, contracts, and change surface.

## Tests that define behavior

- [tests/test_lesson_steps_ls6a_edges.py](../../../../../../../tests/test_lesson_steps_ls6a_edges.py) — direct import
  - `test_a_disposition_that_cannot_be_written_never_replaces_the_refusal`

## Modification guidance

- Change persistence mechanics or the owning table-family API here. Schema changes must include a migration, an explicit table role, and rebuild/compatibility review.
- Run the directly importing tests below, then the architecture/import-linter checks when imports or public ownership change.
- Treat `__all__` as an intentional compatibility surface and update consumers and documentation when it changes.

### Regeneration and review checklist

1. Modify [src/learnloop/db/stores/cold_submissions.py](../../../../../../../src/learnloop/db/stores/cold_submissions.py) and its owning tests.
2. Regenerate [[Module Catalog]] so imports, symbols, source provenance, and test anchors remain current.
3. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_validate.py`.
4. If ownership or workflow behavior changed, update the linked canonical concept or workflow note—not a duplicate explanation here.
