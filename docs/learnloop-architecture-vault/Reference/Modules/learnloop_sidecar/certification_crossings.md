---
title: "learnloop_sidecar.certification_crossings"
type: "module-reference"
status: "current"
refactor_status: "ACTIVE"
version: "1.0.0"
source_path: "src/learnloop_sidecar/certification_crossings.py"
source_paths:
  - "src/learnloop_sidecar/certification_crossings.py"
generated: true
generated_at: "2026-11-02"
package: "learnloop_sidecar"
layer: "adapter"
concepts:
  - "Architecture Overview"
workflows:
  - "Goals Exams and Certification Workflow"
aliases:
  - "learnloop_sidecar.certification_crossings module"
  - "src/learnloop_sidecar/certification_crossings.py"
tags:
  - "docs/module"
  - "architecture/reference"
  - "refactor/active"
  - "layer/adapter"
  - "package/learnloop-sidecar"
---

# `learnloop_sidecar.certification_crossings`

> [!info] Generated source reference
> Facts in this note are generated from the Python AST and repository tests, at the commit in [[Reference/_generated|Generated Reference Provenance]]. Purpose and change guidance are conservative inferences from those facts. Regenerate with `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_generate.py`; do not hand-edit generated sections.

Up: [[Reference/Modules/learnloop_sidecar/_package|learnloop_sidecar]] · Root: [[Module Catalog]] · Jump to [[#Public API|API]], [[#Who imports or calls it|callers]], [[#Tests that define behavior|tests]], or [[#Modification guidance|change guidance]].

## Why this module exists

`learnloop_sidecar.certification_crossings` exists within [[Reference/Modules/learnloop_sidecar/_package|learnloop_sidecar]] to own the behavior summarized by its module contract: Certification crossings as the sidecar's readers date them (the knowledge map, the wrap-up): a replay of the grading ledger as it stood (``reader.recap.CertificationCrossings``), injected into the domain projections that cannot import the Reader's recap themselves.

The authoritative system-level explanation remains in [[Architecture Overview]]; this note records where this source module participates rather than restating those concepts.

^module-purpose

## Source facts

| Fact | Value |
|---|---|
| Source | [src/learnloop_sidecar/certification_crossings.py](../../../../../src/learnloop_sidecar/certification_crossings.py) |
| Source lines | 97 |
| Owning package | [[Reference/Modules/learnloop_sidecar/_package|learnloop_sidecar]] |
| Architecture layer | `adapter` |
| Refactor status | `ACTIVE` |

## Public API

- `shared_crossings(vault: Any, repository: Any) -> Any` ([source](../../../../../src/learnloop_sidecar/certification_crossings.py), line 69) — The crossings over the vault's ledger as it stands now: the one kept for this vault and database state, or a new one (kept for the next request when the database can be watched).
- `certified_since(vault: Any, repository: Any) -> Callable[[str, Iterable[str]], dict[str, dict[str, Any]]]` ([source](../../../../../src/learnloop_sidecar/certification_crossings.py), line 87) — Certification crossings as the knowledge map and the wrap-up read them: the LOs demonstrated now that were not at ``after``, each dated by its certifying attempt, from a replay of the grading ledger as it stood (``reader.recap.CertificationCrossings``), never from a ledger cell'…

### Module constants

- `_SHARED` ([src/learnloop_sidecar/certification_crossings.py](../../../../../src/learnloop_sidecar/certification_crossings.py), line 34)

## Internal implementation anchors

- `class _Shared` ([source](../../../../../src/learnloop_sidecar/certification_crossings.py), line 25)
- `_identity(database: str) -> tuple[int, int] | None` ([source](../../../../../src/learnloop_sidecar/certification_crossings.py), line 37)
- `_commit_version(database: str) -> tuple[Any, ...] | None` ([source](../../../../../src/learnloop_sidecar/certification_crossings.py), line 45) — (path, file identity, ``data_version``, the watcher's ``total_changes``), or None when it cannot be watched.

## Who imports or calls it

> [!note] Static evidence boundary
> “Calls” below means a direct call through a statically imported name that the AST can resolve. Registry, entry-point, reflection, and string-based dispatch can add runtime consumers.

- [[Reference/Modules/learnloop_sidecar/handlers/adherence|learnloop_sidecar.handlers.adherence]] — imports `certified_since`; statically calls `certified_since`
- [[Reference/Modules/learnloop_sidecar/handlers/knowledge_map_v3|learnloop_sidecar.handlers.knowledge_map_v3]] — imports `certified_since`; statically calls `certified_since`

## Dependencies

### LearnLoop dependencies

- [[Reference/Modules/learnloop/reader/recap|learnloop.reader.recap]] — imports `CertificationCrossings`; calls `CertificationCrossings`

### Platform and third-party dependencies

- Standard library: `__future__`, `collections`, `os`, `pathlib`, `sqlite3`, `threading`, `typing`
- Third party: none imported directly

## Larger workflow participation

Use this module in context through:

- [[Goals Exams and Certification Workflow]]

Static participation evidence comes from [[Reference/Modules/learnloop_sidecar/handlers/adherence|learnloop_sidecar.handlers.adherence]], [[Reference/Modules/learnloop_sidecar/handlers/knowledge_map_v3|learnloop_sidecar.handlers.knowledge_map_v3]].

The workflow notes own end-to-end sequencing; this reference owns only the module-level source map, contracts, and change surface.

## Tests that define behavior

- [tests/test_certification_crossings_replay_once_per_ledger_state.py](../../../../../tests/test_certification_crossings_replay_once_per_ledger_state.py) — direct import
  - `test_the_map_and_the_wrap_up_share_the_replays_until_the_database_changes`
- [tests/test_wrap_up_receipts_follow_certification_crossings.py](../../../../../tests/test_wrap_up_receipts_follow_certification_crossings.py) — direct import
  - `test_an_answer_takes_no_credit_from_a_certification_made_in_a_later_session`

## Modification guidance

- Change request/response adaptation or presentation here. Put reusable learning policy in its domain package, not in the adapter.
- Run the directly importing tests below, then the architecture/import-linter checks when imports or public ownership change.

### Regeneration and review checklist

1. Modify [src/learnloop_sidecar/certification_crossings.py](../../../../../src/learnloop_sidecar/certification_crossings.py) and its owning tests.
2. Regenerate [[Module Catalog]] so imports, symbols, source provenance, and test anchors remain current.
3. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_validate.py`.
4. If ownership or workflow behavior changed, update the linked canonical concept or workflow note—not a duplicate explanation here.
