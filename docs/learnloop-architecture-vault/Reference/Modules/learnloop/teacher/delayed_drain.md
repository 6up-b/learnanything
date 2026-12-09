---
title: "learnloop.teacher.delayed_drain"
type: "module-reference"
status: "current"
refactor_status: "ACTIVE"
version: "1.0.0"
source_path: "src/learnloop/teacher/delayed_drain.py"
source_paths:
  - "src/learnloop/teacher/delayed_drain.py"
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
  - "learnloop.teacher.delayed_drain module"
  - "src/learnloop/teacher/delayed_drain.py"
tags:
  - "docs/module"
  - "architecture/reference"
  - "refactor/active"
  - "layer/domain"
  - "package/learnloop-teacher"
---

# `learnloop.teacher.delayed_drain`

> [!info] Generated source reference
> Facts in this note are generated from the Python AST and repository tests, at the commit in [[Reference/_generated|Generated Reference Provenance]]. Purpose and change guidance are conservative inferences from those facts. Regenerate with `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_generate.py`; do not hand-edit generated sections.

Up: [[Reference/Modules/learnloop/teacher/_package|learnloop.teacher]] · Root: [[Module Catalog]] · Jump to [[#Public API|API]], [[#Who imports or calls it|callers]], [[#Tests that define behavior|tests]], or [[#Modification guidance|change guidance]].

## Why this module exists

`learnloop.teacher.delayed_drain` exists within [[Reference/Modules/learnloop/teacher/_package|learnloop.teacher]] to own the behavior summarized by its module contract: Every lesson step's admission first screens and publishes the vault's due generated delayed checks.

The authoritative system-level explanation remains in [[Architecture Overview]]; this note records where this source module participates rather than restating those concepts.

^module-purpose

## Source facts

| Fact | Value |
|---|---|
| Source | [src/learnloop/teacher/delayed_drain.py](../../../../../../src/learnloop/teacher/delayed_drain.py) |
| Source lines | 160 |
| Owning package | [[Reference/Modules/learnloop/teacher/_package|learnloop.teacher]] |
| Architecture layer | `domain` |
| Refactor status | `ACTIVE` |

## Public API

- `class DrainOutcome` ([source](../../../../../../src/learnloop/teacher/delayed_drain.py), line 41) — What one drain did, by check item id.
- `drain_due(vault: Any, repository: Any, *, clock: Clock | None=None) -> DrainOutcome` ([source](../../../../../../src/learnloop/teacher/delayed_drain.py), line 50) — The drain (module docstring), on ``vault``: the step's own item snapshot, refreshed at its admission; each publication is added to it.
- `screen_due_now(items: Any, repository: Any, check: Any, *, clock: Clock | None) -> str | None` ([source](../../../../../../src/learnloop/teacher/delayed_drain.py), line 126) — A written generated check whose screen is due, screened now against ``items`` (the caller's item view, read before this call): a partial receipt's check against its lesson's journal as it stands, on or after its date (one write transaction, recorded with the turn it read); a clo…

### Module constants

- `LOG` ([src/learnloop/teacher/delayed_drain.py](../../../../../../src/learnloop/teacher/delayed_drain.py), line 34)
- `PUBLISHED` ([src/learnloop/teacher/delayed_drain.py](../../../../../../src/learnloop/teacher/delayed_drain.py), line 36)
- `REJECTED` ([src/learnloop/teacher/delayed_drain.py](../../../../../../src/learnloop/teacher/delayed_drain.py), line 37)

### Explicit exports

`__all__` declares:

- `DrainOutcome`
- `PUBLISHED`
- `REJECTED`
- `drain_due`
- `screen_due_now`

## Internal implementation anchors

- `_attempt(vault: Any, repository: Any, check: Any, *, at_serve: bool, now: str, clock: Clock | None) -> str | None` ([source](../../../../../../src/learnloop/teacher/delayed_drain.py), line 83)
- `_current(repository: Any, check: Any) -> Any` ([source](../../../../../../src/learnloop/teacher/delayed_drain.py), line 154)

## Who imports or calls it

> [!note] Static evidence boundary
> “Calls” below means a direct call through a statically imported name that the AST can resolve. Registry, entry-point, reflection, and string-based dispatch can add runtime consumers.

- [[Reference/Modules/learnloop/followup_run/lesson_delayed|learnloop.followup_run.lesson_delayed]] — imports `screen_due_now`; statically calls `screen_due_now`
- [[Reference/Modules/learnloop/teacher/service|learnloop.teacher.service]] — imports `module`; statically calls `drain_due`

## Dependencies

### LearnLoop dependencies

- [[Reference/Modules/learnloop/clock|learnloop.clock]] — imports `Clock`, `utc_now_iso`; calls `utc_now_iso`
- [[Reference/Modules/learnloop/db/stores/lesson_delayed_sealed|learnloop.db.stores.lesson_delayed_sealed]] — imports `module`; calls `any_sealed`
- [[Reference/Modules/learnloop/db/stores/lessons|learnloop.db.stores.lessons]] — imports `module`; calls `latest_passing_screen`, `partial_retention_dues`
- [[Reference/Modules/learnloop/scheduling/lesson_delayed|learnloop.scheduling.lesson_delayed]] — imports `module`; calls `checks`, `due_now`
- [[Reference/Modules/learnloop/scheduling/lesson_delayed_serve|learnloop.scheduling.lesson_delayed_serve]] — imports `module`; calls `publish_check`
- [[Reference/Modules/learnloop/teacher/delayed_generated|learnloop.teacher.delayed_generated]] — imports `module`; calls `closed_entry`, `closed_exposure`, `deferred_commitment`, `partial_commitment`, `screen_and_commit`, `screen_at_serve`
- [[Reference/Modules/learnloop/teacher/displays|learnloop.teacher.displays]] — imports `screen_exposure`; calls `screen_exposure`
- [[Reference/Modules/learnloop/teacher/inventory|learnloop.teacher.inventory]] — imports `module`; calls `add_item`

### Platform and third-party dependencies

- Standard library: `__future__`, `dataclasses`, `logging`, `typing`
- Third party: none imported directly

## Larger workflow participation

Use this module in context through:

- [[Initialize a Vault]]
- [[Start a Learning Cycle]]

Static participation evidence comes from [[Reference/Modules/learnloop/followup_run/lesson_delayed|learnloop.followup_run.lesson_delayed]], [[Reference/Modules/learnloop/teacher/service|learnloop.teacher.service]].

The workflow notes own end-to-end sequencing; this reference owns only the module-level source map, contracts, and change surface.

## Tests that define behavior

- [tests/test_lesson_steps_ls6a_drain.py](../../../../../../tests/test_lesson_steps_ls6a_drain.py) — direct import
  - `test_one_check_that_cannot_be_drained_never_stops_the_others`
- [tests/test_teacher_te8a_serve_screen.py](../../../../../../tests/test_teacher_te8a_serve_screen.py) — direct import
  - `test_a_claimed_check_whose_file_was_not_written_is_never_published_after_its_lesson_went_on`

## Modification guidance

- Make changes here when the responsibility remains delayed drain within learnloop.teacher; otherwise move the behavior to its owning boundary.
- Run the directly importing tests below, then the architecture/import-linter checks when imports or public ownership change.
- Treat `__all__` as an intentional compatibility surface and update consumers and documentation when it changes.

### Regeneration and review checklist

1. Modify [src/learnloop/teacher/delayed_drain.py](../../../../../../src/learnloop/teacher/delayed_drain.py) and its owning tests.
2. Regenerate [[Module Catalog]] so imports, symbols, source provenance, and test anchors remain current.
3. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_validate.py`.
4. If ownership or workflow behavior changed, update the linked canonical concept or workflow note—not a duplicate explanation here.
