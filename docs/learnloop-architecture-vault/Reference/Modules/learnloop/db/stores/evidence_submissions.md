---
title: "learnloop.db.stores.evidence_submissions"
type: "module-reference"
status: "current"
refactor_status: "ACTIVE"
version: "1.0.0"
source_path: "src/learnloop/db/stores/evidence_submissions.py"
source_paths:
  - "src/learnloop/db/stores/evidence_submissions.py"
generated: true
generated_at: "2026-11-02"
package: "learnloop.db.stores"
layer: "infrastructure"
concepts:
  - "State and Persistence"
  - "Architecture Overview"
workflows:
  - "Process Model Output"
  - "Inspect Persistent State"
aliases:
  - "learnloop.db.stores.evidence_submissions module"
  - "src/learnloop/db/stores/evidence_submissions.py"
tags:
  - "docs/module"
  - "architecture/reference"
  - "refactor/active"
  - "layer/infrastructure"
  - "package/learnloop-db-stores"
---

# `learnloop.db.stores.evidence_submissions`

> [!info] Generated source reference
> Facts in this note are generated from the Python AST and repository tests, at the commit in [[Reference/_generated|Generated Reference Provenance]]. Purpose and change guidance are conservative inferences from those facts. Regenerate with `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_generate.py`; do not hand-edit generated sections.

Up: [[Reference/Modules/learnloop/db/stores/_package|learnloop.db.stores]] · Root: [[Module Catalog]] · Jump to [[#Public API|API]], [[#Who imports or calls it|callers]], [[#Tests that define behavior|tests]], or [[#Modification guidance|change guidance]].

## Why this module exists

`learnloop.db.stores.evidence_submissions` exists within [[Reference/Modules/learnloop/db/stores/_package|learnloop.db.stores]] to own the behavior summarized by its module contract: Persistence of the submission records (migration 285): what a submission was when its evidence became final at the server, the help it had taken, and which record each attempt or causal report was applied from.

The authoritative system-level explanation remains in [[State and Persistence]], [[Architecture Overview]]; this note records where this source module participates rather than restating those concepts.

^module-purpose

## Source facts

| Fact | Value |
|---|---|
| Source | [src/learnloop/db/stores/evidence_submissions.py](../../../../../../../src/learnloop/db/stores/evidence_submissions.py) |
| Source lines | 125 |
| Owning package | [[Reference/Modules/learnloop/db/stores/_package|learnloop.db.stores]] |
| Architecture layer | `infrastructure` |
| Refactor status | `ACTIVE` |

## Public API

- `find_revision(connection: sqlite3.Connection, *, source: str, submission_key: str, revision_hash: str) -> str | None` ([source](../../../../../../../src/learnloop/db/stores/evidence_submissions.py), line 27) — The record of exactly this revision (source, key, payload and binding), or None.
- `records_for_key(connection: sqlite3.Connection, *, source: str, submission_key: str) -> list[dict[str, Any]]` ([source](../../../../../../../src/learnloop/db/stores/evidence_submissions.py), line 37) — Every record of one source's key, oldest first: id, item, interpretation and the decoded payload.
- `record_identity(connection: sqlite3.Connection, record_id: str) -> tuple[str, str | None, str] | None` ([source](../../../../../../../src/learnloop/db/stores/evidence_submissions.py), line 47) — A record's (owner kind, item, interpretation): what its application must agree with; None when it is gone.
- `verdict_watermark(connection: sqlite3.Connection) -> int` ([source](../../../../../../../src/learnloop/db/stores/evidence_submissions.py), line 55) — The largest reveal verdict seq committed (0 before any): the verdict knowledge a record holds.
- `anchors(connection: sqlite3.Connection, practice_item_id: str | None, *, excluding_attempt_id: str | None=None) -> dict[str, Any]` ([source](../../../../../../../src/learnloop/db/stores/evidence_submissions.py), line 61) — The item's anchors as they stand on ``connection``: the frontier (the largest cutoff among its ``submit_order`` applications), the largest position among its ``legacy`` applications, its latest attempt with no link or a ``historical`` one, and its latest attempt; each attempt by…
- `insert_record(connection: sqlite3.Connection, record: Mapping[str, Any], help_rows: Iterable[tuple[str, str, str]]) -> None` ([source](../../../../../../../src/learnloop/db/stores/evidence_submissions.py), line 98) — One record and its help rows (``(help_kind, help_id, counted_as)``), together: the record declares how many help rows it has, so none can be added after this call.
- `insert_application(connection: sqlite3.Connection, *, owner_kind: str, owner_id: str, submission_id: str, practice_item_id: str | None, interpretation: str, applied_at: str) -> None` ([source](../../../../../../../src/learnloop/db/stores/evidence_submissions.py), line 113) — The link from an applied owner to its record; its position is the evidence order's maximum, read in this statement under the application's write lock.

### Module constants

- `RECORDS` ([src/learnloop/db/stores/evidence_submissions.py](../../../../../../../src/learnloop/db/stores/evidence_submissions.py), line 14)
- `HELP` ([src/learnloop/db/stores/evidence_submissions.py](../../../../../../../src/learnloop/db/stores/evidence_submissions.py), line 15)
- `APPLICATIONS` ([src/learnloop/db/stores/evidence_submissions.py](../../../../../../../src/learnloop/db/stores/evidence_submissions.py), line 16)
- `_RECORD_COLUMNS` ([src/learnloop/db/stores/evidence_submissions.py](../../../../../../../src/learnloop/db/stores/evidence_submissions.py), line 18)

### Explicit exports

`__all__` declares:

- `APPLICATIONS`
- `HELP`
- `RECORDS`
- `anchors`
- `find_revision`
- `insert_application`
- `insert_record`
- `record_identity`
- `records_for_key`
- `verdict_watermark`

## Internal implementation anchors

No private top-level function or class definition is declared in this file.

## Who imports or calls it

> [!note] Static evidence boundary
> “Calls” below means a direct call through a statically imported name that the AST can resolve. Registry, entry-point, reflection, and string-based dispatch can add runtime consumers.

- [[Reference/Modules/learnloop/attempts/evidence_capture|learnloop.attempts.evidence_capture]] — imports `module`; statically calls `anchors`, `find_revision`, `insert_application`, `insert_record`, `record_identity`, `records_for_key`, `verdict_watermark`

## Dependencies

### LearnLoop dependencies

- [[Reference/Modules/learnloop/db/evidence_order|learnloop.db.evidence_order]] — imports `module`

### Platform and third-party dependencies

- Standard library: `__future__`, `collections`, `json`, `sqlite3`, `typing`
- Third party: none imported directly

## Larger workflow participation

Use this module in context through:

- [[Process Model Output]]
- [[Inspect Persistent State]]

Static participation evidence comes from [[Reference/Modules/learnloop/attempts/evidence_capture|learnloop.attempts.evidence_capture]].

The workflow notes own end-to-end sequencing; this reference owns only the module-level source map, contracts, and change surface.

## Tests that define behavior

- [tests/test_lesson_steps_ls6b_inertness.py](../../../../../../../tests/test_lesson_steps_ls6b_inertness.py) — direct import
  - `test_a_shadow_write_that_fails_changes_neither_the_answer_nor_any_existing_table`

## Modification guidance

- Change persistence mechanics or the owning table-family API here. Schema changes must include a migration, an explicit table role, and rebuild/compatibility review.
- Run the directly importing tests below, then the architecture/import-linter checks when imports or public ownership change.
- Treat `__all__` as an intentional compatibility surface and update consumers and documentation when it changes.

### Regeneration and review checklist

1. Modify [src/learnloop/db/stores/evidence_submissions.py](../../../../../../../src/learnloop/db/stores/evidence_submissions.py) and its owning tests.
2. Regenerate [[Module Catalog]] so imports, symbols, source provenance, and test anchors remain current.
3. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_validate.py`.
4. If ownership or workflow behavior changed, update the linked canonical concept or workflow note—not a duplicate explanation here.
