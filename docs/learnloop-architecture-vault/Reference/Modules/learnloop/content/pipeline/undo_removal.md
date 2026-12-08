---
title: "learnloop.content.pipeline.undo_removal"
type: "module-reference"
status: "current"
refactor_status: "ACTIVE"
version: "1.0.0"
source_path: "src/learnloop/content/pipeline/undo_removal.py"
source_paths:
  - "src/learnloop/content/pipeline/undo_removal.py"
generated: true
generated_at: "2026-11-02"
package: "learnloop.content.pipeline"
layer: "domain"
concepts:
  - "Learning System"
  - "AI Architecture"
workflows:
  - "Import Canonical Sources"
  - "Build a Study Map"
aliases:
  - "learnloop.content.pipeline.undo_removal module"
  - "src/learnloop/content/pipeline/undo_removal.py"
tags:
  - "docs/module"
  - "architecture/reference"
  - "refactor/active"
  - "layer/domain"
  - "package/learnloop-content-pipeline"
---

# `learnloop.content.pipeline.undo_removal`

> [!info] Generated source reference
> Facts in this note are generated from the Python AST and repository tests, at the commit in [[Reference/_generated|Generated Reference Provenance]]. Purpose and change guidance are conservative inferences from those facts. Regenerate with `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_generate.py`; do not hand-edit generated sections.

Up: [[Reference/Modules/learnloop/content/pipeline/_package|learnloop.content.pipeline]] · Root: [[Module Catalog]] · Jump to [[#Public API|API]], [[#Who imports or calls it|callers]], [[#Tests that define behavior|tests]], or [[#Modification guidance|change guidance]].

## Why this module exists

`learnloop.content.pipeline.undo_removal` exists within [[Reference/Modules/learnloop/content/pipeline/_package|learnloop.content.pipeline]] to own the behavior summarized by its module contract: What a book's Undo removes of the coverage an append applied by itself (KX4, the orchestrator's Undo ruling).

The authoritative system-level explanation remains in [[Learning System]], [[AI Architecture]]; this note records where this source module participates rather than restating those concepts.

^module-purpose

## Source facts

| Fact | Value |
|---|---|
| Source | [src/learnloop/content/pipeline/undo_removal.py](../../../../../../../src/learnloop/content/pipeline/undo_removal.py) |
| Source lines | 358 |
| Owning package | [[Reference/Modules/learnloop/content/pipeline/_package|learnloop.content.pipeline]] |
| Architecture layer | `domain` |
| Refactor status | `ACTIVE` |

## Public API

- `class UndoRemoval` ([source](../../../../../../../src/learnloop/content/pipeline/undo_removal.py), line 68) — One proposal's Undo removal: the items removed and the items kept, each kept one with its reason.
  - `removed_item_ids(self) -> list[str]` (line 76; public)
- `auto_applied_item_ids(repository: Repository, proposal_id: str) -> set[str]` ([source](../../../../../../../src/learnloop/content/pipeline/undo_removal.py), line 80) — The proposal's items its ``ingest_auto_apply`` records name as applied without a tap.
- `plan_removal(vault: LoadedVault, repository: Repository, proposal_id: str, *, rejected_by_undo: Collection[str]) -> UndoRemoval` ([source](../../../../../../../src/learnloop/content/pipeline/undo_removal.py), line 92) — What the Undo removes of ``proposal_id``'s auto-applied coverage, and what it keeps and why (pure but for reads).
- `execute_removal(root: Path, repository: Repository, removal: UndoRemoval, *, clock: Clock | None) -> None` ([source](../../../../../../../src/learnloop/content/pipeline/undo_removal.py), line 152) — Delete what :func:`plan_removal` let through, in :data:`REMOVAL_ORDER`, then mark each item rejected with a content event, its own source passages removed, and the learner state synced.
- `removal_record(removal: UndoRemoval, *, source_id: str) -> Any` ([source](../../../../../../../src/learnloop/content/pipeline/undo_removal.py), line 198) — The decision record of one proposal's Undo removal (pure): what it removed, and what it kept and why.
- `kept_after_undo(repository: Repository, proposal_ids: Iterable[str]) -> list[dict[str, str]]` ([source](../../../../../../../src/learnloop/content/pipeline/undo_removal.py), line 216) — What the latest Undo removal of each proposal kept (for the book card).
- `kept_title(vault: LoadedVault, entry: Mapping[str, str]) -> str` ([source](../../../../../../../src/learnloop/content/pipeline/undo_removal.py), line 261) — A kept item's title as the vault has it now (a kept item stays in the vault).

### Module constants

- `INGEST_UNDO_REMOVAL` ([src/learnloop/content/pipeline/undo_removal.py](../../../../../../../src/learnloop/content/pipeline/undo_removal.py), line 41)
- `REMOVAL_ORDER` ([src/learnloop/content/pipeline/undo_removal.py](../../../../../../../src/learnloop/content/pipeline/undo_removal.py), line 44)
- `CREATION_RECORDS` ([src/learnloop/content/pipeline/undo_removal.py](../../../../../../../src/learnloop/content/pipeline/undo_removal.py), line 47)
- `KEPT_WORDS` ([src/learnloop/content/pipeline/undo_removal.py](../../../../../../../src/learnloop/content/pipeline/undo_removal.py), line 58)

## Internal implementation anchors

- `_entity_id(item: Mapping[str, Any]) -> str` ([source](../../../../../../../src/learnloop/content/pipeline/undo_removal.py), line 234)
- `_owning_learning_object(item: Mapping[str, Any]) -> str | None` ([source](../../../../../../../src/learnloop/content/pipeline/undo_removal.py), line 239)
- `_exists(vault: LoadedVault, kind: str, entity_id: str, item: Mapping[str, Any]) -> bool` ([source](../../../../../../../src/learnloop/content/pipeline/undo_removal.py), line 246)
- `_names(text: str, entity_id: str) -> bool` ([source](../../../../../../../src/learnloop/content/pipeline/undo_removal.py), line 269)
- `_vault_texts(vault: LoadedVault) -> list[tuple[tuple[str, str], str]]` ([source](../../../../../../../src/learnloop/content/pipeline/undo_removal.py), line 273) — Every vault entity that can refer to another, as ``((kind, id), its JSON)``.
- `_pending_texts(repository: Repository, rejected_by_undo: Collection[str]) -> list[str]` ([source](../../../../../../../src/learnloop/content/pipeline/undo_removal.py), line 295)
- `_linked_elsewhere(repository: Repository, proposal_id: str, entity_ids: Collection[str]) -> set[str]` ([source](../../../../../../../src/learnloop/content/pipeline/undo_removal.py), line 304) — Entities a source passage of another proposal (or of none) is attached to.
- `_with_learner_evidence(repository: Repository, entity_ids: Collection[str]) -> set[str]` ([source](../../../../../../../src/learnloop/content/pipeline/undo_removal.py), line 318) — The ids any learner evidence names (module docstring: what is scanned, and why that is complete).

## Who imports or calls it

> [!note] Static evidence boundary
> “Calls” below means a direct call through a statically imported name that the AST can resolve. Registry, entry-point, reflection, and string-based dispatch can add runtime consumers.

- [[Reference/Modules/learnloop/content/pipeline/add_source|learnloop.content.pipeline.add_source]] — imports `INGEST_UNDO_REMOVAL`, `KEPT_WORDS`, `execute_removal`, `kept_after_undo`, `kept_title`, `plan_removal`, `removal_record`; statically calls `execute_removal`, `kept_after_undo`, `kept_title`, `plan_removal`, `removal_record`

## Dependencies

### LearnLoop dependencies

- [[Reference/Modules/learnloop/clock|learnloop.clock]] — imports `Clock`, `utc_now_iso`; calls `utc_now_iso`
- [[Reference/Modules/learnloop/content/synthesis/source_set_synthesis|learnloop.content.synthesis.source_set_synthesis]] — imports `INGEST_AUTO_APPLY`
- [[Reference/Modules/learnloop/db/repositories|learnloop.db.repositories]] — imports `Repository`
- [[Reference/Modules/learnloop/db/table_roles|learnloop.db.table_roles]] — imports `TableRole`, `role_for_table`, `user_table_names`; calls `role_for_table`, `user_table_names`
- [[Reference/Modules/learnloop/ids|learnloop.ids]] — imports `new_ulid`; calls `new_ulid`
- [[Reference/Modules/learnloop/provenance|learnloop.provenance]] — imports `module`; calls `DecisionRecord`, `read_naming`, `ref`
- [[Reference/Modules/learnloop/substrate/state_sync|learnloop.substrate.state_sync]] — imports `sync_vault_state`; calls `sync_vault_state`
- [[Reference/Modules/learnloop/vault/loader|learnloop.vault.loader]] — imports `load_vault`; calls `load_vault`
- [[Reference/Modules/learnloop/vault/models|learnloop.vault.models]] — imports `LoadedVault`
- [[Reference/Modules/learnloop/vault/writer|learnloop.vault.writer]] — imports `delete_concept`, `delete_concept_edge`, `delete_facet`, `delete_learning_object`, `delete_practice_item`

### Platform and third-party dependencies

- Standard library: `__future__`, `collections`, `dataclasses`, `json`, `pathlib`, `typing`
- Third party: none imported directly

## Larger workflow participation

Use this module in context through:

- [[Import Canonical Sources]]
- [[Build a Study Map]]

Static participation evidence comes from [[Reference/Modules/learnloop/content/pipeline/add_source|learnloop.content.pipeline.add_source]].

The workflow notes own end-to-end sequencing; this reference owns only the module-level source map, contracts, and change surface.

## Tests that define behavior

- [tests/test_append_new_coverage_auto_apply.py](../../../../../../../tests/test_append_new_coverage_auto_apply.py) — direct import

## Modification guidance

- Change undo removal policy here when content owns the invariant; expose cross-domain use through public names and avoid new private or function-local dependency edges.
- Run the directly importing tests below, then the architecture/import-linter checks when imports or public ownership change.

### Regeneration and review checklist

1. Modify [src/learnloop/content/pipeline/undo_removal.py](../../../../../../../src/learnloop/content/pipeline/undo_removal.py) and its owning tests.
2. Regenerate [[Module Catalog]] so imports, symbols, source provenance, and test anchors remain current.
3. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_validate.py`.
4. If ownership or workflow behavior changed, update the linked canonical concept or workflow note—not a duplicate explanation here.
