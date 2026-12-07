---
title: "learnloop.scheduling.lesson_delayed_serve"
type: "module-reference"
status: "current"
refactor_status: "ACTIVE"
version: "1.0.0"
source_path: "src/learnloop/scheduling/lesson_delayed_serve.py"
source_paths:
  - "src/learnloop/scheduling/lesson_delayed_serve.py"
generated: true
generated_at: "2026-11-02"
package: "learnloop.scheduling"
layer: "domain"
concepts:
  - "Learning System"
workflows:
  - "Start a Learning Cycle"
  - "Continue a Learning Cycle"
aliases:
  - "learnloop.scheduling.lesson_delayed_serve module"
  - "src/learnloop/scheduling/lesson_delayed_serve.py"
tags:
  - "docs/module"
  - "architecture/reference"
  - "refactor/active"
  - "layer/domain"
  - "package/learnloop-scheduling"
---

# `learnloop.scheduling.lesson_delayed_serve`

> [!info] Generated source reference
> Facts in this note are generated from the Python AST and repository tests, at the commit in [[Reference/_generated|Generated Reference Provenance]]. Purpose and change guidance are conservative inferences from those facts. Regenerate with `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_generate.py`; do not hand-edit generated sections.

Up: [[Reference/Modules/learnloop/scheduling/_package|learnloop.scheduling]] · Root: [[Module Catalog]] · Jump to [[#Public API|API]], [[#Who imports or calls it|callers]], [[#Tests that define behavior|tests]], or [[#Modification guidance|change guidance]].

## Why this module exists

`learnloop.scheduling.lesson_delayed_serve` exists within [[Reference/Modules/learnloop/scheduling/_package|learnloop.scheduling]] to own the behavior summarized by its module contract: A lesson's generated delayed check, served: its sealed question becomes an ordinary item (teacher TE6, §7.2 step 4).

The authoritative system-level explanation remains in [[Learning System]]; this note records where this source module participates rather than restating those concepts.

^module-purpose

## Source facts

| Fact | Value |
|---|---|
| Source | [src/learnloop/scheduling/lesson_delayed_serve.py](../../../../../../src/learnloop/scheduling/lesson_delayed_serve.py) |
| Source lines | 271 |
| Owning package | [[Reference/Modules/learnloop/scheduling/_package|learnloop.scheduling]] |
| Architecture layer | `domain` |
| Refactor status | `ACTIVE` |

## Public API

- `publish_due(vault: Any, repository: Any, *, session_id: str | None=None, clock: Clock | None=None) -> list[str]` ([source](../../../../../../src/learnloop/scheduling/lesson_delayed_serve.py), line 46) — Publish every ready generated check due now and not exposed (and repair a served one's missing file); the vault snapshot gains each item.
- `claim(vault: Any, repository: Any, check: LD.DelayedCheck, content: Any, *, now: str, session_id: str | None, clock: Clock | None, detail: dict[str, Any] | None=None) -> str | None` ([source](../../../../../../src/learnloop/scheduling/lesson_delayed_serve.py), line 108) — The serve's claim on a ready check, in the caller's transaction: ``exposed`` (recorded) when its topic was shown since its commitment; ``content_gone`` (nothing recorded: the caller reads it again, settled) when the vault cannot hold its question; else ``served`` with FG1's iden…
- `publish_claimed(vault: Any, repository: Any, check: LD.DelayedCheck, *, clock: Clock | None) -> bool` ([source](../../../../../../src/learnloop/scheduling/lesson_delayed_serve.py), line 136) — TE8a: the file of a check its job claimed (screened again and served in that transaction), published now rather than at the next build (``_publish``'s served path: read again under both locks).
- `unpublishable(vault: Any, payload: dict[str, Any]) -> str | None` ([source](../../../../../../src/learnloop/scheduling/lesson_delayed_serve.py), line 157) — Why the vault cannot hold the sealed item now (the vault writer's own checks, asked of the snapshot), or None.
- `unsettled(vault: Any) -> bool` ([source](../../../../../../src/learnloop/scheduling/lesson_delayed_serve.py), line 232) — Whether the snapshot's loader could not read some vault file (or saw the vault change while it read).

### Module constants

- `LOG` ([src/learnloop/scheduling/lesson_delayed_serve.py](../../../../../../src/learnloop/scheduling/lesson_delayed_serve.py), line 41)
- `PUBLISH_PURPOSE` ([src/learnloop/scheduling/lesson_delayed_serve.py](../../../../../../src/learnloop/scheduling/lesson_delayed_serve.py), line 43)
- `_UNREADABLE_SUFFIXES` ([src/learnloop/scheduling/lesson_delayed_serve.py](../../../../../../src/learnloop/scheduling/lesson_delayed_serve.py), line 229)

### Explicit exports

`__all__` declares:

- `claim`
- `publish_claimed`
- `publish_due`
- `unpublishable`

## Internal implementation anchors

- `_current(repository: Any, check: LD.DelayedCheck) -> LD.DelayedCheck | None` ([source](../../../../../../src/learnloop/scheduling/lesson_delayed_serve.py), line 84)
- `_still_ready(repository: Any, check: LD.DelayedCheck | None) -> bool` ([source](../../../../../../src/learnloop/scheduling/lesson_delayed_serve.py), line 88) — Ready and not withdrawn (retired, missing or exposed), as the ledgers read now.
- `_write_event(repository: Any, check: LD.DelayedCheck, event: str, *, reason: str | None=None, detail: dict[str, Any], clock: Clock | None) -> bool` ([source](../../../../../../src/learnloop/scheduling/lesson_delayed_serve.py), line 98)
- `_latest_turn(repository: Any, lesson_id: str) -> int` ([source](../../../../../../src/learnloop/scheduling/lesson_delayed_serve.py), line 143)
- `_screen_again(repository: Any, check: LD.DelayedCheck, *, clock: Clock | None) -> None` ([source](../../../../../../src/learnloop/scheduling/lesson_delayed_serve.py), line 149) — TE8a: the check's job queued to screen it (and claim it on a pass); a job already queued or running is left.
- `_publish(vault: Any, repository: Any, check: LD.DelayedCheck, *, now: str, session_id: str | None, clock: Clock | None, at_serve: bool=False) -> bool` ([source](../../../../../../src/learnloop/scheduling/lesson_delayed_serve.py), line 178)
- `_record_content_gone(vault: Any, repository: Any, check: LD.DelayedCheck, payload: dict[str, Any], *, clock: Clock | None) -> None` ([source](../../../../../../src/learnloop/scheduling/lesson_delayed_serve.py), line 239) — Record the check missing (``content_gone``) only when a settled reading of the vault, made holding the vault lock, still cannot hold its question; withdraw its identity if it was served and not answered.

## Who imports or calls it

> [!note] Static evidence boundary
> “Calls” below means a direct call through a statically imported name that the AST can resolve. Registry, entry-point, reflection, and string-based dispatch can add runtime consumers.

- [[Reference/Modules/learnloop/followup_run/lesson_delayed|learnloop.followup_run.lesson_delayed]] — imports `publish_claimed`; statically calls `publish_claimed`
- [[Reference/Modules/learnloop/scheduling/scheduler|learnloop.scheduling.scheduler]] — imports `publish_due`; statically calls `publish_due`
- [[Reference/Modules/learnloop/teacher/delayed_generated|learnloop.teacher.delayed_generated]] — imports `claim`; statically calls `claim`

## Dependencies

### LearnLoop dependencies

- [[Reference/Modules/learnloop/clock|learnloop.clock]] — imports `Clock`, `utc_now_iso`; calls `utc_now_iso`
- [[Reference/Modules/learnloop/content/sources/exam_material|learnloop.content.sources.exam_material]] — imports `SNAPSHOT_UNSETTLED`
- [[Reference/Modules/learnloop/db/stores/lesson_delayed_sealed|learnloop.db.stores.lesson_delayed_sealed]] — imports `module`; calls `any_sealed`, `sealed_content`
- [[Reference/Modules/learnloop/db/stores/lessons|learnloop.db.stores.lessons]] — imports `module`; calls `partial_retention_dues`
- [[Reference/Modules/learnloop/followup_serve/delayed_access|learnloop.followup_serve.delayed_access]] — imports `module`; calls `access`
- [[Reference/Modules/learnloop/followup_serve/identity|learnloop.followup_serve.identity]] — imports `module`; calls `item_revision`, `withdraw`
- [[Reference/Modules/learnloop/followup_serve/publish|learnloop.followup_serve.publish]] — imports `register_parked`, `write_parked_file`; calls `register_parked`, `write_parked_file`
- [[Reference/Modules/learnloop/followup_serve/queue|learnloop.followup_serve.queue]] — imports `module`; calls `screen_lesson_delayed_again`
- [[Reference/Modules/learnloop/scheduling/lesson_delayed|learnloop.scheduling.lesson_delayed]] — imports `module`; calls `answer_after`, `checks`, `due_now`, `exposure_since`, `write_event`
- [[Reference/Modules/learnloop/vault/loader|learnloop.vault.loader]] — imports `load_vault`; calls `load_vault`
- [[Reference/Modules/learnloop/vault/models|learnloop.vault.models]] — imports `PracticeItem`
- [[Reference/Modules/learnloop/vault_lock|learnloop.vault_lock]] — imports `vault_mutation_lock`; calls `vault_mutation_lock`

### Platform and third-party dependencies

- Standard library: `__future__`, `logging`, `typing`
- Third party: `pydantic`

## Larger workflow participation

Use this module in context through:

- [[Start a Learning Cycle]]
- [[Continue a Learning Cycle]]

Static participation evidence comes from [[Reference/Modules/learnloop/followup_run/lesson_delayed|learnloop.followup_run.lesson_delayed]], [[Reference/Modules/learnloop/scheduling/scheduler|learnloop.scheduling.scheduler]], [[Reference/Modules/learnloop/teacher/delayed_generated|learnloop.teacher.delayed_generated]].

The workflow notes own end-to-end sequencing; this reference owns only the module-level source map, contracts, and change surface.

## Tests that define behavior

- [tests/test_teacher_te6_publication.py](../../../../../../tests/test_teacher_te6_publication.py) — direct import

## Modification guidance

- Change lesson delayed serve policy here when scheduling owns the invariant; expose cross-domain use through public names and avoid new private or function-local dependency edges.
- Run the directly importing tests below, then the architecture/import-linter checks when imports or public ownership change.
- Treat `__all__` as an intentional compatibility surface and update consumers and documentation when it changes.

### Regeneration and review checklist

1. Modify [src/learnloop/scheduling/lesson_delayed_serve.py](../../../../../../src/learnloop/scheduling/lesson_delayed_serve.py) and its owning tests.
2. Regenerate [[Module Catalog]] so imports, symbols, source provenance, and test anchors remain current.
3. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_validate.py`.
4. If ownership or workflow behavior changed, update the linked canonical concept or workflow note—not a duplicate explanation here.
