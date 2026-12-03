---
title: "learnloop.db.stores.assessment_hold"
type: "module-reference"
status: "current"
refactor_status: "ACTIVE"
version: "1.0.0"
source_path: "src/learnloop/db/stores/assessment_hold.py"
source_paths:
  - "src/learnloop/db/stores/assessment_hold.py"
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
  - "learnloop.db.stores.assessment_hold module"
  - "src/learnloop/db/stores/assessment_hold.py"
tags:
  - "docs/module"
  - "architecture/reference"
  - "refactor/active"
  - "layer/infrastructure"
  - "package/learnloop-db-stores"
---

# `learnloop.db.stores.assessment_hold`

> [!info] Generated source reference
> Facts in this note are generated from the Python AST and repository tests, at the commit in [[Reference/_generated|Generated Reference Provenance]]. Purpose and change guidance are conservative inferences from those facts. Regenerate with `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_generate.py`; do not hand-edit generated sections.

Up: [[Reference/Modules/learnloop/db/stores/_package|learnloop.db.stores]] · Root: [[Module Catalog]] · Jump to [[#Public API|API]], [[#Who imports or calls it|callers]], [[#Tests that define behavior|tests]], or [[#Modification guidance|change guidance]].

## Why this module exists

`learnloop.db.stores.assessment_hold` exists within [[Reference/Modules/learnloop/db/stores/_package|learnloop.db.stores]] to own the behavior summarized by its module contract: Which items an assessment holds, read once: the one SQL reading behind ``exam_material.held_items``.

The authoritative system-level explanation remains in [[State and Persistence]], [[Architecture Overview]]; this note records where this source module participates rather than restating those concepts.

^module-purpose

## Source facts

| Fact | Value |
|---|---|
| Source | [src/learnloop/db/stores/assessment_hold.py](../../../../../../../src/learnloop/db/stores/assessment_hold.py) |
| Source lines | 103 |
| Owning package | [[Reference/Modules/learnloop/db/stores/_package|learnloop.db.stores]] |
| Architecture layer | `infrastructure` |
| Refactor status | `ACTIVE` |

## Public API

- `delayed_check_states(connection: Any, item_ids: Iterable[str] | None=None) -> dict[str, str]` ([source](../../../../../../../src/learnloop/db/stores/assessment_hold.py), line 40) — ``{item id: state}`` for the lesson delayed checks among ``item_ids`` (every one when None).
- `held_items(connection: Any, item_ids: Iterable[str] | None=None) -> dict[str, str]` ([source](../../../../../../../src/learnloop/db/stores/assessment_hold.py), line 81) — ``{item id: kind}`` for the held items among ``item_ids`` (every one when None): :data:`EXAM` or :data:`DELAYED_CHECK`.

### Module constants

- `DELAYED_SOURCE` ([src/learnloop/db/stores/assessment_hold.py](../../../../../../../src/learnloop/db/stores/assessment_hold.py), line 23)
- `HELD_STATES` ([src/learnloop/db/stores/assessment_hold.py](../../../../../../../src/learnloop/db/stores/assessment_hold.py), line 26)

### Explicit exports

`__all__` declares:

- `ANSWERED`
- `DELAYED_CHECK`
- `DELAYED_SOURCE`
- `EXAM`
- `HELD_STATES`
- `RESERVED`
- `SERVED`
- `WITHDRAWN`
- `delayed_check_states`
- `held_items`

## Internal implementation anchors

- `_present(connection: Any, table: str) -> bool` ([source](../../../../../../../src/learnloop/db/stores/assessment_hold.py), line 29)
- `_wanted(item_ids: Iterable[str] | None) -> list[str] | None` ([source](../../../../../../../src/learnloop/db/stores/assessment_hold.py), line 34)

## Who imports or calls it

> [!note] Static evidence boundary
> “Calls” below means a direct call through a statically imported name that the AST can resolve. Registry, entry-point, reflection, and string-based dispatch can add runtime consumers.

- [[Reference/Modules/learnloop/content/sources/exam_material|learnloop.content.sources.exam_material]] — imports `module`; statically calls `held_items`
- [[Reference/Modules/learnloop/followup_serve/delayed_access|learnloop.followup_serve.delayed_access]] — imports `module`; statically calls `delayed_check_states`

## Dependencies

### LearnLoop dependencies

No internal Python dependency was found by static analysis.

### Platform and third-party dependencies

- Standard library: `__future__`, `collections`, `typing`
- Third party: none imported directly

## Larger workflow participation

Use this module in context through:

- [[Inspect Persistent State]]
- [[Doctor Migrations and Recovery]]

Static participation evidence comes from [[Reference/Modules/learnloop/content/sources/exam_material|learnloop.content.sources.exam_material]], [[Reference/Modules/learnloop/followup_serve/delayed_access|learnloop.followup_serve.delayed_access]].

The workflow notes own end-to-end sequencing; this reference owns only the module-level source map, contracts, and change surface.

## Tests that define behavior

No test imports this module directly. These tests exercise a direct production consumer:

- [tests/ad1_codex_rereview_fixes_helpers.py](../../../../../../../tests/ad1_codex_rereview_fixes_helpers.py) — imports consumer [[Reference/Modules/learnloop/content/sources/exam_material|learnloop.content.sources.exam_material]]
- [tests/ad23_contract_helpers.py](../../../../../../../tests/ad23_contract_helpers.py) — imports consumer [[Reference/Modules/learnloop/content/sources/exam_material|learnloop.content.sources.exam_material]]
- [tests/figures_codex_review_helpers.py](../../../../../../../tests/figures_codex_review_helpers.py) — imports consumer [[Reference/Modules/learnloop/content/sources/exam_material|learnloop.content.sources.exam_material]]
- [tests/mcp_c1a_landing_helpers.py](../../../../../../../tests/mcp_c1a_landing_helpers.py) — imports consumer [[Reference/Modules/learnloop/content/sources/exam_material|learnloop.content.sources.exam_material]]
- [tests/reread_safety_helpers.py](../../../../../../../tests/reread_safety_helpers.py) — imports consumer [[Reference/Modules/learnloop/content/sources/exam_material|learnloop.content.sources.exam_material]]
- [tests/reread_safety_landing_helpers.py](../../../../../../../tests/reread_safety_landing_helpers.py) — imports consumer [[Reference/Modules/learnloop/content/sources/exam_material|learnloop.content.sources.exam_material]]
- [tests/router_card_helpers.py](../../../../../../../tests/router_card_helpers.py) — imports consumer [[Reference/Modules/learnloop/content/sources/exam_material|learnloop.content.sources.exam_material]]
- [tests/router_card_reading_gaps_helpers.py](../../../../../../../tests/router_card_reading_gaps_helpers.py) — imports consumer [[Reference/Modules/learnloop/content/sources/exam_material|learnloop.content.sources.exam_material]]
- [tests/test_ad1_fix_round4.py](../../../../../../../tests/test_ad1_fix_round4.py) — imports consumer [[Reference/Modules/learnloop/content/sources/exam_material|learnloop.content.sources.exam_material]]
- [tests/test_ad1_fix_round5.py](../../../../../../../tests/test_ad1_fix_round5.py) — imports consumer [[Reference/Modules/learnloop/content/sources/exam_material|learnloop.content.sources.exam_material]]
- [tests/test_ad1_fix_round6.py](../../../../../../../tests/test_ad1_fix_round6.py) — imports consumer [[Reference/Modules/learnloop/content/sources/exam_material|learnloop.content.sources.exam_material]]
- [tests/test_ad23_contract.py](../../../../../../../tests/test_ad23_contract.py) — imports consumer [[Reference/Modules/learnloop/content/sources/exam_material|learnloop.content.sources.exam_material]]

## Modification guidance

- Change persistence mechanics or the owning table-family API here. Schema changes must include a migration, an explicit table role, and rebuild/compatibility review.
- Run the directly importing tests below, then the architecture/import-linter checks when imports or public ownership change.
- Treat `__all__` as an intentional compatibility surface and update consumers and documentation when it changes.

### Regeneration and review checklist

1. Modify [src/learnloop/db/stores/assessment_hold.py](../../../../../../../src/learnloop/db/stores/assessment_hold.py) and its owning tests.
2. Regenerate [[Module Catalog]] so imports, symbols, source provenance, and test anchors remain current.
3. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_validate.py`.
4. If ownership or workflow behavior changed, update the linked canonical concept or workflow note—not a duplicate explanation here.
