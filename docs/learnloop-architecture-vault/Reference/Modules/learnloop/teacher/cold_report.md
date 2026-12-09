---
title: "learnloop.teacher.cold_report"
type: "module-reference"
status: "current"
refactor_status: "ACTIVE"
version: "1.0.0"
source_path: "src/learnloop/teacher/cold_report.py"
source_paths:
  - "src/learnloop/teacher/cold_report.py"
generated: true
generated_at: "2026-11-02"
package: "learnloop.teacher"
layer: "domain"
concepts:
  - "Architecture Overview"
workflows:
  - "Initialize a Vault"
  - "Start a Learning Cycle"
aliases:
  - "learnloop.teacher.cold_report module"
  - "src/learnloop/teacher/cold_report.py"
tags:
  - "docs/module"
  - "architecture/reference"
  - "refactor/active"
  - "layer/domain"
  - "package/learnloop-teacher"
---

# `learnloop.teacher.cold_report`

> [!info] Generated source reference
> Facts in this note are generated from the Python AST and repository tests, at the commit in [[Reference/_generated|Generated Reference Provenance]]. Purpose and change guidance are conservative inferences from those facts. Regenerate with `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_generate.py`; do not hand-edit generated sections.

Up: [[Reference/Modules/learnloop/teacher/_package|learnloop.teacher]] · Root: [[Module Catalog]] · Jump to [[#Public API|API]], [[#Who imports or calls it|callers]], [[#Tests that define behavior|tests]], or [[#Modification guidance|change guidance]].

## Why this module exists

`learnloop.teacher.cold_report` exists within [[Reference/Modules/learnloop/teacher/_package|learnloop.teacher]] to own the behavior summarized by its module contract: The counters of what became of cold submissions, read from their stored admissions and dispositions alone.

The authoritative system-level explanation remains in [[Architecture Overview]]; this note records where this source module participates rather than restating those concepts.

^module-purpose

## Source facts

| Fact | Value |
|---|---|
| Source | [src/learnloop/teacher/cold_report.py](../../../../../../src/learnloop/teacher/cold_report.py) |
| Source lines | 92 |
| Owning package | [[Reference/Modules/learnloop/teacher/_package|learnloop.teacher]] |
| Architecture layer | `domain` |
| Refactor status | `ACTIVE` |

## Public API

- `report(repository: Any) -> dict[str, Any]` ([source](../../../../../../src/learnloop/teacher/cold_report.py), line 26)

### Module constants

- `FIGURES` ([src/learnloop/teacher/cold_report.py](../../../../../../src/learnloop/teacher/cold_report.py), line 21)
- `LESSON_LISTS` ([src/learnloop/teacher/cold_report.py](../../../../../../src/learnloop/teacher/cold_report.py), line 23)

### Explicit exports

`__all__` declares:

- `FIGURES`
- `report`

## Internal implementation anchors

- `_answered_cold(connection: Any, key: str, item_id: str, attempt_id: str | None) -> bool` ([source](../../../../../../src/learnloop/teacher/cold_report.py), line 76) — Whether the recorded attempt answered its measurement cold, as that measurement's own ledger says: the cold task consumed by it, or the delayed check answered by it unprimed with no exposure recorded.

## Who imports or calls it

> [!note] Static evidence boundary
> “Calls” below means a direct call through a statically imported name that the AST can resolve. Registry, entry-point, reflection, and string-based dispatch can add runtime consumers.

- [[Reference/Modules/learnloop/teacher/report|learnloop.teacher.report]] — imports `module`; statically calls `report`

## Dependencies

### LearnLoop dependencies

- [[Reference/Modules/learnloop/attempts/cold_outcomes|learnloop.attempts.cold_outcomes]] — imports `module`; calls `lesson_names`

### Platform and third-party dependencies

- Standard library: `__future__`, `collections`, `json`, `typing`
- Third party: none imported directly

## Larger workflow participation

Use this module in context through:

- [[Initialize a Vault]]
- [[Start a Learning Cycle]]

Static participation evidence comes from [[Reference/Modules/learnloop/teacher/report|learnloop.teacher.report]].

The workflow notes own end-to-end sequencing; this reference owns only the module-level source map, contracts, and change surface.

## Tests that define behavior

- [tests/test_lesson_steps_ls6a_edges.py](../../../../../../tests/test_lesson_steps_ls6a_edges.py) — direct import
  - `test_a_delayed_checks_overlap_is_read_learning_object_wide_and_counted_decisive`
- [tests/test_lesson_steps_ls6a_measurement.py](../../../../../../tests/test_lesson_steps_ls6a_measurement.py) — direct import
  - `test_a_process_killed_between_admission_and_decision_leaves_an_unresolved_admission_a_resend_resolves`
  - `test_the_report_counts_each_disposition_over_admitted_cold_submissions`

## Modification guidance

- Make changes here when the responsibility remains cold report within learnloop.teacher; otherwise move the behavior to its owning boundary.
- Run the directly importing tests below, then the architecture/import-linter checks when imports or public ownership change.
- Treat `__all__` as an intentional compatibility surface and update consumers and documentation when it changes.

### Regeneration and review checklist

1. Modify [src/learnloop/teacher/cold_report.py](../../../../../../src/learnloop/teacher/cold_report.py) and its owning tests.
2. Regenerate [[Module Catalog]] so imports, symbols, source provenance, and test anchors remain current.
3. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_validate.py`.
4. If ownership or workflow behavior changed, update the linked canonical concept or workflow note—not a duplicate explanation here.
