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

`learnloop.db.stores.evidence_submissions` exists within [[Reference/Modules/learnloop/db/stores/_package|learnloop.db.stores]] to own the behavior summarized by its module contract: Persistence of the submission records (migration 285): what a submission was when its evidence became final at the server, and the help it had taken.

The authoritative system-level explanation remains in [[State and Persistence]], [[Architecture Overview]]; this note records where this source module participates rather than restating those concepts.

^module-purpose

## Source facts

| Fact | Value |
|---|---|
| Source | [src/learnloop/db/stores/evidence_submissions.py](../../../../../../../src/learnloop/db/stores/evidence_submissions.py) |
| Source lines | 88 |
| Owning package | [[Reference/Modules/learnloop/db/stores/_package|learnloop.db.stores]] |
| Architecture layer | `infrastructure` |
| Refactor status | `ACTIVE` |

## Public API

- `find_revision(connection: sqlite3.Connection, *, source: str, submission_key: str, revision_hash: str) -> str | None` ([source](../../../../../../../src/learnloop/db/stores/evidence_submissions.py), line 30) — The record of exactly this revision (source, key, payload and binding), or None.
- `verdict_watermark(connection: sqlite3.Connection) -> int` ([source](../../../../../../../src/learnloop/db/stores/evidence_submissions.py), line 38) — The largest reveal verdict seq committed (0 before any): the verdict knowledge a record holds.
- `anchors(connection: sqlite3.Connection, practice_item_id: str | None) -> dict[str, Any]` ([source](../../../../../../../src/learnloop/db/stores/evidence_submissions.py), line 54) — The anchors a capture reads, each one indexed lookup: the largest ``legacy`` application position and the item's latest attempt.
- `insert_record(connection: sqlite3.Connection, record: Mapping[str, Any], help_rows: Iterable[tuple[str, str, str]]) -> None` ([source](../../../../../../../src/learnloop/db/stores/evidence_submissions.py), line 71) — One record and its help rows (``(help_kind, help_id, counted_as)``), together: the record declares how many help rows it has, and each row takes an ordinal below that count, so none can be added after this call.

### Module constants

- `RECORDS` ([src/learnloop/db/stores/evidence_submissions.py](../../../../../../../src/learnloop/db/stores/evidence_submissions.py), line 12)
- `HELP` ([src/learnloop/db/stores/evidence_submissions.py](../../../../../../../src/learnloop/db/stores/evidence_submissions.py), line 13)
- `APPLICATIONS` ([src/learnloop/db/stores/evidence_submissions.py](../../../../../../../src/learnloop/db/stores/evidence_submissions.py), line 14)
- `_RECORD_COLUMNS` ([src/learnloop/db/stores/evidence_submissions.py](../../../../../../../src/learnloop/db/stores/evidence_submissions.py), line 16)
- `REVISION` ([src/learnloop/db/stores/evidence_submissions.py](../../../../../../../src/learnloop/db/stores/evidence_submissions.py), line 27)
- `LAST_ATTEMPT` ([src/learnloop/db/stores/evidence_submissions.py](../../../../../../../src/learnloop/db/stores/evidence_submissions.py), line 46)
- `LEGACY_POSITION` ([src/learnloop/db/stores/evidence_submissions.py](../../../../../../../src/learnloop/db/stores/evidence_submissions.py), line 50)

### Explicit exports

`__all__` declares:

- `APPLICATIONS`
- `HELP`
- `LAST_ATTEMPT`
- `LEGACY_POSITION`
- `RECORDS`
- `REVISION`
- `anchors`
- `find_revision`
- `insert_record`
- `verdict_watermark`

## Internal implementation anchors

No private top-level function or class definition is declared in this file.

## Who imports or calls it

> [!note] Static evidence boundary
> “Calls” below means a direct call through a statically imported name that the AST can resolve. Registry, entry-point, reflection, and string-based dispatch can add runtime consumers.

- [[Reference/Modules/learnloop/attempts/evidence_capture|learnloop.attempts.evidence_capture]] — imports `module`; statically calls `anchors`, `find_revision`, `insert_record`, `verdict_watermark`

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

Static participation evidence comes from [[Reference/Modules/learnloop/attempts/evidence_capture|learnloop.attempts.evidence_capture]].

The workflow notes own end-to-end sequencing; this reference owns only the module-level source map, contracts, and change surface.

## Tests that define behavior

- [tests/evidence_shadow_helpers.py](../../../../../../../tests/evidence_shadow_helpers.py) — direct import
- [tests/test_lesson_steps_ls6b_inertness.py](../../../../../../../tests/test_lesson_steps_ls6b_inertness.py) — direct import
  - `test_a_full_database_inside_the_capture_leaves_the_whole_answer_as_the_stub_does`
- [tests/test_lesson_steps_ls6b_order.py](../../../../../../../tests/test_lesson_steps_ls6b_order.py) — direct import
  - `test_a_resend_finds_its_revision_by_one_probe_of_the_unique_identity`
  - `test_the_two_anchors_a_capture_reads_are_bounded_index_lookups`

## Modification guidance

- Change persistence mechanics or the owning table-family API here. Schema changes must include a migration, an explicit table role, and rebuild/compatibility review.
- Run the directly importing tests below, then the architecture/import-linter checks when imports or public ownership change.
- Treat `__all__` as an intentional compatibility surface and update consumers and documentation when it changes.

### Regeneration and review checklist

1. Modify [src/learnloop/db/stores/evidence_submissions.py](../../../../../../../src/learnloop/db/stores/evidence_submissions.py) and its owning tests.
2. Regenerate [[Module Catalog]] so imports, symbols, source provenance, and test anchors remain current.
3. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_validate.py`.
4. If ownership or workflow behavior changed, update the linked canonical concept or workflow note—not a duplicate explanation here.
