---
title: "learnloop.followup_serve.publish"
type: "module-reference"
status: "current"
refactor_status: "ACTIVE"
version: "1.0.0"
source_path: "src/learnloop/followup_serve/publish.py"
source_paths:
  - "src/learnloop/followup_serve/publish.py"
generated: true
generated_at: "2026-11-02"
package: "learnloop.followup_serve"
layer: "domain"
concepts:
  - "Architecture Overview"
workflows:
  - "Initialize a Vault"
  - "Start a Learning Cycle"
aliases:
  - "learnloop.followup_serve.publish module"
  - "src/learnloop/followup_serve/publish.py"
tags:
  - "docs/module"
  - "architecture/reference"
  - "refactor/active"
  - "layer/domain"
  - "package/learnloop-followup-serve"
---

# `learnloop.followup_serve.publish`

> [!info] Generated source reference
> Facts in this note are generated from the Python AST and repository tests, at the commit in [[Reference/_generated|Generated Reference Provenance]]. Purpose and change guidance are conservative inferences from those facts. Regenerate with `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_generate.py`; do not hand-edit generated sections.

Up: [[Reference/Modules/learnloop/followup_serve/_package|learnloop.followup_serve]] · Root: [[Module Catalog]] · Jump to [[#Public API|API]], [[#Who imports or calls it|callers]], [[#Tests that define behavior|tests]], or [[#Modification guidance|change guidance]].

## Why this module exists

`learnloop.followup_serve.publish` exists within [[Reference/Modules/learnloop/followup_serve/_package|learnloop.followup_serve]] to own the behavior summarized by its module contract: A generated question becomes a parked practice item: its identity first, then its file.

The authoritative system-level explanation remains in [[Architecture Overview]]; this note records where this source module participates rather than restating those concepts.

^module-purpose

## Source facts

| Fact | Value |
|---|---|
| Source | [src/learnloop/followup_serve/publish.py](../../../../../../src/learnloop/followup_serve/publish.py) |
| Source lines | 61 |
| Owning package | [[Reference/Modules/learnloop/followup_serve/_package|learnloop.followup_serve]] |
| Architecture layer | `domain` |
| Refactor status | `ACTIVE` |

## Public API

- `register_parked(repository: Repository, *, family: Mapping[str, Any], revision: str, source: str, workflow_id: str | None=None, episode_id: str | None=None, clock: Clock | None=None) -> None` ([source](../../../../../../src/learnloop/followup_serve/publish.py), line 20) — The identity and the parking family link, in the caller's transaction (or one of their own).
- `write_parked_file(vault: Any, repository: Repository, payload: Mapping[str, Any], *, clock: Clock | None=None, from_snapshot: bool=False) -> Any` ([source](../../../../../../src/learnloop/followup_serve/publish.py), line 31) — The item's file and its inactive state row, stamped with the content hash state sync would stamp (so a rebuild reproduces the row).
- `publish_parked(vault: Any, repository: Repository, payload: Mapping[str, Any], *, family: Mapping[str, Any], revision: str, source: str, workflow_id: str | None=None, episode_id: str | None=None, clock: Clock | None=None) -> Any` ([source](../../../../../../src/learnloop/followup_serve/publish.py), line 51) — Identity and family link, then the file (the follow-up mint).

### Explicit exports

`__all__` declares:

- `publish_parked`
- `register_parked`
- `write_parked_file`

## Internal implementation anchors

No private top-level function or class definition is declared in this file.

## Who imports or calls it

> [!note] Static evidence boundary
> “Calls” below means a direct call through a statically imported name that the AST can resolve. Registry, entry-point, reflection, and string-based dispatch can add runtime consumers.

- [[Reference/Modules/learnloop/followup_run/admission|learnloop.followup_run.admission]] — imports `publish_parked`; statically calls `publish_parked`
- [[Reference/Modules/learnloop/scheduling/lesson_delayed_serve|learnloop.scheduling.lesson_delayed_serve]] — imports `register_parked`, `write_parked_file`; statically calls `register_parked`, `write_parked_file`

## Dependencies

### LearnLoop dependencies

- [[Reference/Modules/learnloop/clock|learnloop.clock]] — imports `Clock`
- [[Reference/Modules/learnloop/db/repositories|learnloop.db.repositories]] — imports `Repository`
- [[Reference/Modules/learnloop/followup_serve/identity|learnloop.followup_serve.identity]] — imports `module`; calls `register`
- [[Reference/Modules/learnloop/vault/hashes|learnloop.vault.hashes]] — imports `practice_item_hash`; calls `practice_item_hash`
- [[Reference/Modules/learnloop/vault/models|learnloop.vault.models]] — imports `PracticeItem`
- [[Reference/Modules/learnloop/vault/writer|learnloop.vault.writer]] — imports `upsert_practice_item`; calls `upsert_practice_item`

### Platform and third-party dependencies

- Standard library: `__future__`, `collections`, `typing`
- Third party: none imported directly

## Larger workflow participation

Use this module in context through:

- [[Initialize a Vault]]
- [[Start a Learning Cycle]]

Static participation evidence comes from [[Reference/Modules/learnloop/followup_run/admission|learnloop.followup_run.admission]], [[Reference/Modules/learnloop/scheduling/lesson_delayed_serve|learnloop.scheduling.lesson_delayed_serve]].

The workflow notes own end-to-end sequencing; this reference owns only the module-level source map, contracts, and change surface.

## Tests that define behavior

- [tests/test_lesson_steps_ls6a_drain.py](../../../../../../tests/test_lesson_steps_ls6a_drain.py) — direct import
  - `test_a_crash_between_claim_and_file_is_repaired_before_the_next_turn`
  - `test_a_failing_file_write_leaves_the_check_claimed_and_the_step_goes_on`
- [tests/test_teacher_te6_publication.py](../../../../../../tests/test_teacher_te6_publication.py) — direct import
  - `test_a_lost_file_is_not_repaired_once_the_check_is_exposed`
  - `test_a_served_checks_administration_survives_a_moment_its_learning_object_is_unreadable`
  - `test_one_checks_publication_failure_never_stops_today`
  - `test_the_file_step_takes_the_vault_lock_before_its_transaction_and_writes_inside_it`
- [tests/test_teacher_te8a_serve_screen.py](../../../../../../tests/test_teacher_te8a_serve_screen.py) — direct import
  - `test_a_claimed_check_whose_file_was_not_written_is_never_published_after_its_lesson_went_on`

## Modification guidance

- Make changes here when the responsibility remains publish within learnloop.followup_serve; otherwise move the behavior to its owning boundary.
- Run the directly importing tests below, then the architecture/import-linter checks when imports or public ownership change.
- Treat `__all__` as an intentional compatibility surface and update consumers and documentation when it changes.

### Regeneration and review checklist

1. Modify [src/learnloop/followup_serve/publish.py](../../../../../../src/learnloop/followup_serve/publish.py) and its owning tests.
2. Regenerate [[Module Catalog]] so imports, symbols, source provenance, and test anchors remain current.
3. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_validate.py`.
4. If ownership or workflow behavior changed, update the linked canonical concept or workflow note—not a duplicate explanation here.
