---
title: "learnloop.followup_serve.delayed_access"
type: "module-reference"
status: "current"
refactor_status: "ACTIVE"
version: "1.0.0"
source_path: "src/learnloop/followup_serve/delayed_access.py"
source_paths:
  - "src/learnloop/followup_serve/delayed_access.py"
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
  - "learnloop.followup_serve.delayed_access module"
  - "src/learnloop/followup_serve/delayed_access.py"
tags:
  - "docs/module"
  - "architecture/reference"
  - "refactor/active"
  - "layer/domain"
  - "package/learnloop-followup-serve"
---

# `learnloop.followup_serve.delayed_access`

> [!info] Generated source reference
> Facts in this note are generated from the Python AST and repository tests, at the commit in [[Reference/_generated|Generated Reference Provenance]]. Purpose and change guidance are conservative inferences from those facts. Regenerate with `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_generate.py`; do not hand-edit generated sections.

Up: [[Reference/Modules/learnloop/followup_serve/_package|learnloop.followup_serve]] · Root: [[Module Catalog]] · Jump to [[#Public API|API]], [[#Who imports or calls it|callers]], [[#Tests that define behavior|tests]], or [[#Modification guidance|change guidance]].

## Why this module exists

`learnloop.followup_serve.delayed_access` exists within [[Reference/Modules/learnloop/followup_serve/_package|learnloop.followup_serve]] to own the behavior summarized by its module contract: The one content-access decision for a lesson's generated delayed check (teacher TE6; FG1 §4.2's ``lesson_delayed`` row; spec_teacher_v2 §7.2).

The authoritative system-level explanation remains in [[Architecture Overview]]; this note records where this source module participates rather than restating those concepts.

^module-purpose

## Source facts

| Fact | Value |
|---|---|
| Source | [src/learnloop/followup_serve/delayed_access.py](../../../../../../src/learnloop/followup_serve/delayed_access.py) |
| Source lines | 108 |
| Owning package | [[Reference/Modules/learnloop/followup_serve/_package|learnloop.followup_serve]] |
| Architecture layer | `domain` |
| Refactor status | `ACTIVE` |

## Public API

- `access(repository: Any, item_id: str) -> str | None` ([source](../../../../../../src/learnloop/followup_serve/delayed_access.py), line 80) — The item's state under this decision, or None when it is not a lesson's delayed check.
- `accesses(repository: Any) -> dict[str, str]` ([source](../../../../../../src/learnloop/followup_serve/delayed_access.py), line 87) — Every lesson delayed check's state, read once (a door that filters many items).
- `content_withheld_ids(repository: Any) -> frozenset[str]` ([source](../../../../../../src/learnloop/followup_serve/delayed_access.py), line 94) — The delayed checks whose question and key no door shows (everything but an answered one).
- `may_show(repository: Any, item_id: str) -> bool` ([source](../../../../../../src/learnloop/followup_serve/delayed_access.py), line 100) — Whether a door may show the item's question and key, as far as this decision goes (an item that is not a delayed check: yes; other protection still applies).

### Module constants

- `SOURCE` ([src/learnloop/followup_serve/delayed_access.py](../../../../../../src/learnloop/followup_serve/delayed_access.py), line 28)
- `CONTENT_WITHHELD` ([src/learnloop/followup_serve/delayed_access.py](../../../../../../src/learnloop/followup_serve/delayed_access.py), line 31)

### Explicit exports

`__all__` declares:

- `ANSWERED`
- `CONTENT_WITHHELD`
- `RESERVED`
- `SERVED`
- `SOURCE`
- `WITHDRAWN`
- `access`
- `accesses`
- `content_withheld_ids`
- `may_show`

## Internal implementation anchors

- `_present(connection: Any, table: str) -> bool` ([source](../../../../../../src/learnloop/followup_serve/delayed_access.py), line 34)
- `_decide(connection: Any, item_ids: Iterable[str] | None) -> dict[str, str]` ([source](../../../../../../src/learnloop/followup_serve/delayed_access.py), line 39)

## Who imports or calls it

> [!note] Static evidence boundary
> “Calls” below means a direct call through a statically imported name that the AST can resolve. Registry, entry-point, reflection, and string-based dispatch can add runtime consumers.

- [[Reference/Modules/learnloop/adaptive_difficulty/protection|learnloop.adaptive_difficulty.protection]] — imports `content_withheld_ids`; statically calls `content_withheld_ids`
- [[Reference/Modules/learnloop/followup_serve/identity|learnloop.followup_serve.identity]] — imports `module`
- [[Reference/Modules/learnloop/learner_protection|learnloop.learner_protection]] — imports `content_withheld_ids`; statically calls `content_withheld_ids`
- [[Reference/Modules/learnloop/scheduling/lesson_delayed_serve|learnloop.scheduling.lesson_delayed_serve]] — imports `module`; statically calls `access`
- [[Reference/Modules/learnloop/tutor/tutor_qa|learnloop.tutor.tutor_qa]] — imports `module`; statically calls `may_show`
- [[Reference/Modules/learnloop_sidecar/delayed_check_doors|learnloop_sidecar.delayed_check_doors]] — imports `module`; statically calls `access`
- [[Reference/Modules/learnloop_sidecar/handlers/inspector|learnloop_sidecar.handlers.inspector]] — imports `module`; statically calls `content_withheld_ids`
- [[Reference/Modules/learnloop_sidecar/serving|learnloop_sidecar.serving]] — imports `module`; statically calls `access`

## Dependencies

### LearnLoop dependencies

No internal Python dependency was found by static analysis.

### Platform and third-party dependencies

- Standard library: `__future__`, `collections`, `typing`
- Third party: none imported directly

## Larger workflow participation

Use this module in context through:

- [[Initialize a Vault]]
- [[Start a Learning Cycle]]

Static participation evidence comes from [[Reference/Modules/learnloop/adaptive_difficulty/protection|learnloop.adaptive_difficulty.protection]], [[Reference/Modules/learnloop/followup_serve/identity|learnloop.followup_serve.identity]], [[Reference/Modules/learnloop/learner_protection|learnloop.learner_protection]], [[Reference/Modules/learnloop/scheduling/lesson_delayed_serve|learnloop.scheduling.lesson_delayed_serve]], [[Reference/Modules/learnloop/tutor/tutor_qa|learnloop.tutor.tutor_qa]] and 3 more.

The workflow notes own end-to-end sequencing; this reference owns only the module-level source map, contracts, and change surface.

## Tests that define behavior

- [tests/test_teacher_te6_content_access.py](../../../../../../tests/test_teacher_te6_content_access.py) — direct import
  - `test_the_decision_names_each_state`
- [tests/test_teacher_te6_published_doors.py](../../../../../../tests/test_teacher_te6_published_doors.py) — direct import
  - `test_once_answered_the_tutor_and_ad_see_it_again`

## Modification guidance

- Make changes here when the responsibility remains delayed access within learnloop.followup_serve; otherwise move the behavior to its owning boundary.
- Run the directly importing tests below, then the architecture/import-linter checks when imports or public ownership change.
- Treat `__all__` as an intentional compatibility surface and update consumers and documentation when it changes.

### Regeneration and review checklist

1. Modify [src/learnloop/followup_serve/delayed_access.py](../../../../../../src/learnloop/followup_serve/delayed_access.py) and its owning tests.
2. Regenerate [[Module Catalog]] so imports, symbols, source provenance, and test anchors remain current.
3. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_validate.py`.
4. If ownership or workflow behavior changed, update the linked canonical concept or workflow note—not a duplicate explanation here.
