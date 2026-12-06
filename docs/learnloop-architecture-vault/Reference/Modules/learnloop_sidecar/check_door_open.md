---
title: "learnloop_sidecar.check_door_open"
type: "module-reference"
status: "current"
refactor_status: "ACTIVE"
version: "1.0.0"
source_path: "src/learnloop_sidecar/check_door_open.py"
source_paths:
  - "src/learnloop_sidecar/check_door_open.py"
generated: true
generated_at: "2026-11-02"
package: "learnloop_sidecar"
layer: "adapter"
concepts:
  - "Architecture Overview"
workflows:
  - "Initialize a Vault"
  - "Start a Learning Cycle"
  - "Import Canonical Sources"
  - "Process Model Output"
  - "Inspect Persistent State"
aliases:
  - "learnloop_sidecar.check_door_open module"
  - "src/learnloop_sidecar/check_door_open.py"
tags:
  - "docs/module"
  - "architecture/reference"
  - "refactor/active"
  - "layer/adapter"
  - "package/learnloop-sidecar"
---

# `learnloop_sidecar.check_door_open`

> [!info] Generated source reference
> Facts in this note are generated from the Python AST and repository tests, at the commit in [[Reference/_generated|Generated Reference Provenance]]. Purpose and change guidance are conservative inferences from those facts. Regenerate with `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_generate.py`; do not hand-edit generated sections.

Up: [[Reference/Modules/learnloop_sidecar/_package|learnloop_sidecar]] · Root: [[Module Catalog]] · Jump to [[#Public API|API]], [[#Who imports or calls it|callers]], [[#Tests that define behavior|tests]], or [[#Modification guidance|change guidance]].

## Why this module exists

`learnloop_sidecar.check_door_open` exists within [[Reference/Modules/learnloop_sidecar/_package|learnloop_sidecar]] to own the behavior summarized by its module contract: Every registered method the check's door leaves as it is while an inline check is open (``check_door.OPEN``).

The authoritative system-level explanation remains in [[Architecture Overview]]; this note records where this source module participates rather than restating those concepts.

^module-purpose

## Source facts

| Fact | Value |
|---|---|
| Source | [src/learnloop_sidecar/check_door_open.py](../../../../../src/learnloop_sidecar/check_door_open.py) |
| Source lines | 137 |
| Owning package | [[Reference/Modules/learnloop_sidecar/_package|learnloop_sidecar]] |
| Architecture layer | `adapter` |
| Refactor status | `ACTIVE` |

## Public API

No public top-level function or class definition is declared in this file.

### Module constants

- `OPEN` ([src/learnloop_sidecar/check_door_open.py](../../../../../src/learnloop_sidecar/check_door_open.py), line 14)

## Internal implementation anchors

No private top-level function or class definition is declared in this file.

## Who imports or calls it

> [!note] Static evidence boundary
> “Calls” below means a direct call through a statically imported name that the AST can resolve. Registry, entry-point, reflection, and string-based dispatch can add runtime consumers.

- [[Reference/Modules/learnloop_sidecar/check_door|learnloop_sidecar.check_door]] — imports `OPEN`

## Dependencies

### LearnLoop dependencies

No internal Python dependency was found by static analysis.

### Platform and third-party dependencies

- Standard library: `__future__`
- Third party: none imported directly

## Larger workflow participation

Use this module in context through:

- [[Initialize a Vault]]
- [[Start a Learning Cycle]]
- [[Import Canonical Sources]]
- [[Process Model Output]]
- [[Inspect Persistent State]]

Static participation evidence comes from [[Reference/Modules/learnloop_sidecar/check_door|learnloop_sidecar.check_door]].

The workflow notes own end-to-end sequencing; this reference owns only the module-level source map, contracts, and change surface.

## Tests that define behavior

No test imports this module directly. These tests exercise a direct production consumer:

- [tests/check_door_helpers.py](../../../../../tests/check_door_helpers.py) — imports consumer [[Reference/Modules/learnloop_sidecar/check_door|learnloop_sidecar.check_door]]
- [tests/test_check_door_scope.py](../../../../../tests/test_check_door_scope.py) — imports consumer [[Reference/Modules/learnloop_sidecar/check_door|learnloop_sidecar.check_door]]
- [tests/test_check_door_withheld.py](../../../../../tests/test_check_door_withheld.py) — imports consumer [[Reference/Modules/learnloop_sidecar/check_door|learnloop_sidecar.check_door]]
- [tests/test_check_open_door_census.py](../../../../../tests/test_check_open_door_census.py) — imports consumer [[Reference/Modules/learnloop_sidecar/check_door|learnloop_sidecar.check_door]]

## Modification guidance

- Change request/response adaptation or presentation here. Put reusable learning policy in its domain package, not in the adapter.
- Run the directly importing tests below, then the architecture/import-linter checks when imports or public ownership change.

### Regeneration and review checklist

1. Modify [src/learnloop_sidecar/check_door_open.py](../../../../../src/learnloop_sidecar/check_door_open.py) and its owning tests.
2. Regenerate [[Module Catalog]] so imports, symbols, source provenance, and test anchors remain current.
3. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_validate.py`.
4. If ownership or workflow behavior changed, update the linked canonical concept or workflow note—not a duplicate explanation here.
