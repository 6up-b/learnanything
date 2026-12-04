---
title: "learnloop.db.stores.lesson_delayed_sealed"
type: "module-reference"
status: "current"
refactor_status: "ACTIVE"
version: "1.0.0"
source_path: "src/learnloop/db/stores/lesson_delayed_sealed.py"
source_paths:
  - "src/learnloop/db/stores/lesson_delayed_sealed.py"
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
  - "learnloop.db.stores.lesson_delayed_sealed module"
  - "src/learnloop/db/stores/lesson_delayed_sealed.py"
tags:
  - "docs/module"
  - "architecture/reference"
  - "refactor/active"
  - "layer/infrastructure"
  - "package/learnloop-db-stores"
---

# `learnloop.db.stores.lesson_delayed_sealed`

> [!info] Generated source reference
> Facts in this note are generated from the Python AST and repository tests, at the commit in [[Reference/_generated|Generated Reference Provenance]]. Purpose and change guidance are conservative inferences from those facts. Regenerate with `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_generate.py`; do not hand-edit generated sections.

Up: [[Reference/Modules/learnloop/db/stores/_package|learnloop.db.stores]] · Root: [[Module Catalog]] · Jump to [[#Public API|API]], [[#Who imports or calls it|callers]], [[#Tests that define behavior|tests]], or [[#Modification guidance|change guidance]].

## Why this module exists

`learnloop.db.stores.lesson_delayed_sealed` exists within [[Reference/Modules/learnloop/db/stores/_package|learnloop.db.stores]] to own the behavior summarized by its module contract: A lesson's generated delayed check, sealed from its writing until its serve (teacher TE6; migration 279).

The authoritative system-level explanation remains in [[State and Persistence]], [[Architecture Overview]]; this note records where this source module participates rather than restating those concepts.

^module-purpose

## Source facts

| Fact | Value |
|---|---|
| Source | [src/learnloop/db/stores/lesson_delayed_sealed.py](../../../../../../../src/learnloop/db/stores/lesson_delayed_sealed.py) |
| Source lines | 102 |
| Owning package | [[Reference/Modules/learnloop/db/stores/_package|learnloop.db.stores]] |
| Architecture layer | `infrastructure` |
| Refactor status | `ACTIVE` |

## Public API

- `present(connection: sqlite3.Connection) -> bool` ([source](../../../../../../../src/learnloop/db/stores/lesson_delayed_sealed.py), line 28)
- `any_sealed(connection: sqlite3.Connection) -> bool` ([source](../../../../../../../src/learnloop/db/stores/lesson_delayed_sealed.py), line 33) — Whether any question was ever sealed (a serving build's cheap first question).
- `insert(connection: sqlite3.Connection, row: Mapping[str, Any]) -> None` ([source](../../../../../../../src/learnloop/db/stores/lesson_delayed_sealed.py), line 39) — Seal one question: ``row`` carries the index columns, ``digests`` and ``sealed`` (the practice item's payload and its family link).
- `index(connection: sqlite3.Connection, *, learning_object_id: str | None=None, item_ids: Iterable[str] | None=None) -> list[dict[str, Any]]` ([source](../../../../../../../src/learnloop/db/stores/lesson_delayed_sealed.py), line 56) — The sealed questions' ids, LO, surface family and hashes (never their text), oldest first; [] before 279.
- `reserved_digests(connection: sqlite3.Connection) -> list[dict[str, Any]]` ([source](../../../../../../../src/learnloop/db/stores/lesson_delayed_sealed.py), line 79) — The hashes of every sealed question still waiting for its serve: not served (an ordinary item now, withheld as one), and not missing or exposed (never asked, so an echo of it shows nothing).
- `sealed_content(connection: sqlite3.Connection, item_id: str) -> dict[str, Any] | None` ([source](../../../../../../../src/learnloop/db/stores/lesson_delayed_sealed.py), line 92) — The sealed question itself (``payload``: the practice item it becomes; ``family``: its family link), or None.

### Module constants

- `TABLE` ([src/learnloop/db/stores/lesson_delayed_sealed.py](../../../../../../../src/learnloop/db/stores/lesson_delayed_sealed.py), line 19)
- `INDEX_COLUMNS` ([src/learnloop/db/stores/lesson_delayed_sealed.py](../../../../../../../src/learnloop/db/stores/lesson_delayed_sealed.py), line 21)
- `_INSERT_COLUMNS` ([src/learnloop/db/stores/lesson_delayed_sealed.py](../../../../../../../src/learnloop/db/stores/lesson_delayed_sealed.py), line 25)

### Explicit exports

`__all__` declares:

- `INDEX_COLUMNS`
- `TABLE`
- `any_sealed`
- `index`
- `insert`
- `present`
- `reserved_digests`
- `sealed_content`

## Internal implementation anchors

- `_index_row(cursor: sqlite3.Cursor, raw: Any) -> dict[str, Any]` ([source](../../../../../../../src/learnloop/db/stores/lesson_delayed_sealed.py), line 50)

## Who imports or calls it

> [!note] Static evidence boundary
> “Calls” below means a direct call through a statically imported name that the AST can resolve. Registry, entry-point, reflection, and string-based dispatch can add runtime consumers.

- [[Reference/Modules/learnloop/content/authoring/practice_leakage|learnloop.content.authoring.practice_leakage]] — imports `reserved_digests`; statically calls `reserved_digests`
- [[Reference/Modules/learnloop/followup_run/admission|learnloop.followup_run.admission]] — imports `module`; statically calls `index`
- [[Reference/Modules/learnloop/followup_run/lesson_delayed|learnloop.followup_run.lesson_delayed]] — imports `module`; statically calls `insert`
- [[Reference/Modules/learnloop/scheduling/lesson_delayed_serve|learnloop.scheduling.lesson_delayed_serve]] — imports `module`; statically calls `any_sealed`, `sealed_content`
- [[Reference/Modules/learnloop/teacher/delayed_generated|learnloop.teacher.delayed_generated]] — imports `module`; statically calls `sealed_content`

## Dependencies

### LearnLoop dependencies

No internal Python dependency was found by static analysis.

### Platform and third-party dependencies

- Standard library: `__future__`, `collections`, `json`, `sqlite3`, `typing`
- Third party: none imported directly

## Larger workflow participation

Use this module in context through:

- [[Inspect Persistent State]]
- [[Doctor Migrations and Recovery]]

Static participation evidence comes from [[Reference/Modules/learnloop/content/authoring/practice_leakage|learnloop.content.authoring.practice_leakage]], [[Reference/Modules/learnloop/followup_run/admission|learnloop.followup_run.admission]], [[Reference/Modules/learnloop/followup_run/lesson_delayed|learnloop.followup_run.lesson_delayed]], [[Reference/Modules/learnloop/scheduling/lesson_delayed_serve|learnloop.scheduling.lesson_delayed_serve]], [[Reference/Modules/learnloop/teacher/delayed_generated|learnloop.teacher.delayed_generated]].

The workflow notes own end-to-end sequencing; this reference owns only the module-level source map, contracts, and change surface.

## Tests that define behavior

- [tests/protection_matrix_helpers.py](../../../../../../../tests/protection_matrix_helpers.py) — direct import
- [tests/test_held_authoring_regressions.py](../../../../../../../tests/test_held_authoring_regressions.py) — direct import
  - `test_legacy_sealed_prompt_hash_still_drops_an_exact_duplicate`
  - `test_unrelated_numbers_and_distinct_operators_survive_import`
- [tests/test_lesson_delayed_sealed_census.py](../../../../../../../tests/test_lesson_delayed_sealed_census.py) — direct import
  - `test_the_open_names_return_no_word_of_the_question`

## Modification guidance

- Change persistence mechanics or the owning table-family API here. Schema changes must include a migration, an explicit table role, and rebuild/compatibility review.
- Run the directly importing tests below, then the architecture/import-linter checks when imports or public ownership change.
- Treat `__all__` as an intentional compatibility surface and update consumers and documentation when it changes.

### Regeneration and review checklist

1. Modify [src/learnloop/db/stores/lesson_delayed_sealed.py](../../../../../../../src/learnloop/db/stores/lesson_delayed_sealed.py) and its owning tests.
2. Regenerate [[Module Catalog]] so imports, symbols, source provenance, and test anchors remain current.
3. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_validate.py`.
4. If ownership or workflow behavior changed, update the linked canonical concept or workflow note—not a duplicate explanation here.
