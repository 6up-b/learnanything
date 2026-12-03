---
title: "learnloop.scheduling.kinship_feature"
type: "module-reference"
status: "current"
refactor_status: "DORMANT"
version: "1.0.0"
source_path: "src/learnloop/scheduling/kinship_feature.py"
source_paths:
  - "src/learnloop/scheduling/kinship_feature.py"
generated: true
generated_at: "2026-11-02"
package: "learnloop.scheduling"
layer: "domain"
concepts:
  - "Learning System"
workflows:
  []
aliases:
  - "learnloop.scheduling.kinship_feature module"
  - "src/learnloop/scheduling/kinship_feature.py"
tags:
  - "docs/module"
  - "architecture/reference"
  - "refactor/dormant"
  - "layer/domain"
  - "package/learnloop-scheduling"
---

# `learnloop.scheduling.kinship_feature`

> [!info] Generated source reference
> Facts in this note are generated from the Python AST and repository tests, at the commit in [[Reference/_generated|Generated Reference Provenance]]. Purpose and change guidance are conservative inferences from those facts. Regenerate with `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_generate.py`; do not hand-edit generated sections.

Up: [[Reference/Modules/learnloop/scheduling/_package|learnloop.scheduling]] · Root: [[Module Catalog]] · Jump to [[#Public API|API]], [[#Who imports or calls it|callers]], [[#Tests that define behavior|tests]], or [[#Modification guidance|change guidance]].

## Why this module exists

`learnloop.scheduling.kinship_feature` exists within [[Reference/Modules/learnloop/scheduling/_package|learnloop.scheduling]] to own the behavior summarized by its module contract: Read the historical kernel admission state for the open-world CLI gate.

The authoritative system-level explanation remains in [[Learning System]]; this note records where this source module participates rather than restating those concepts.

^module-purpose

## Source facts

| Fact | Value |
|---|---|
| Source | [src/learnloop/scheduling/kinship_feature.py](../../../../../../src/learnloop/scheduling/kinship_feature.py) |
| Source lines | 43 |
| Owning package | [[Reference/Modules/learnloop/scheduling/_package|learnloop.scheduling]] |
| Architecture layer | `domain` |
| Refactor status | `DORMANT` |

> [!warning] Dormant or disabled boundary
> The source explicitly withholds live workflow authority. Its code/tests remain inspectable, but activation is a separate product and evidence decision.

## Public API

- `model_row(repository: Repository, model_id: str) -> dict[str, Any] | None` ([source](../../../../../../src/learnloop/scheduling/kinship_feature.py), line 15)
- `active_model_id(repository: Repository, *, version: str=DEFAULT_MODEL_VERSION) -> str | None` ([source](../../../../../../src/learnloop/scheduling/kinship_feature.py), line 23)
- `is_admitted(repository: Repository, *, model_id: str | None=None) -> bool` ([source](../../../../../../src/learnloop/scheduling/kinship_feature.py), line 33) — True iff the kernel model has passed its sim admission gate (status ``simulation_validated``).

### Module constants

- `DEFAULT_MODEL_VERSION` ([src/learnloop/scheduling/kinship_feature.py](../../../../../../src/learnloop/scheduling/kinship_feature.py), line 9)
- `ADMISSION_MIN_DISCOUNT_SHIFT` ([src/learnloop/scheduling/kinship_feature.py](../../../../../../src/learnloop/scheduling/kinship_feature.py), line 12)

## Internal implementation anchors

No private top-level function or class definition is declared in this file.

## Who imports or calls it

> [!note] Static evidence boundary
> “Calls” below means a direct call through a statically imported name that the AST can resolve. Registry, entry-point, reflection, and string-based dispatch can add runtime consumers.

- [[Reference/Modules/learnloop/scheduling/open_world_gate|learnloop.scheduling.open_world_gate]] — imports `module`; statically calls `is_admitted`

## Dependencies

### LearnLoop dependencies

- [[Reference/Modules/learnloop/db/repositories|learnloop.db.repositories]] — imports `Repository`

### Platform and third-party dependencies

- Standard library: `__future__`, `typing`
- Third party: none imported directly

## Larger workflow participation

No direct learner/operator workflow is assigned. This module is offline, shadow-only, dormant, or a dependency reached only through the static consumers below.

Static participation evidence comes from [[Reference/Modules/learnloop/scheduling/open_world_gate|learnloop.scheduling.open_world_gate]].

The workflow notes own end-to-end sequencing; this reference owns only the module-level source map, contracts, and change surface.

## Tests that define behavior

No test imports this module directly. These tests exercise a direct production consumer:

- [tests/test_open_world_gate.py](../../../../../../tests/test_open_world_gate.py) — imports consumer [[Reference/Modules/learnloop/scheduling/open_world_gate|learnloop.scheduling.open_world_gate]]

## Modification guidance

- Change kinship feature policy here when scheduling owns the invariant; expose cross-domain use through public names and avoid new private or function-local dependency edges.
- This module is explicitly dormant/disabled. Do not grant it live workflow authority without a product decision, activation evidence, and tests for the newly reachable path.
- Run the directly importing tests below, then the architecture/import-linter checks when imports or public ownership change.

### Regeneration and review checklist

1. Modify [src/learnloop/scheduling/kinship_feature.py](../../../../../../src/learnloop/scheduling/kinship_feature.py) and its owning tests.
2. Regenerate [[Module Catalog]] so imports, symbols, source provenance, and test anchors remain current.
3. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_validate.py`.
4. If ownership or workflow behavior changed, update the linked canonical concept or workflow note—not a duplicate explanation here.
