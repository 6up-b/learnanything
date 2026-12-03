---
title: "learnloop.practice_index.paid_contracts"
type: "module-reference"
status: "current"
refactor_status: "ACTIVE"
version: "1.0.0"
source_path: "src/learnloop/practice_index/paid_contracts.py"
source_paths:
  - "src/learnloop/practice_index/paid_contracts.py"
generated: true
generated_at: "2026-11-02"
package: "learnloop.practice_index"
layer: "domain"
concepts:
  - "Architecture Overview"
workflows:
  - "Initialize a Vault"
  - "Start a Learning Cycle"
aliases:
  - "learnloop.practice_index.paid_contracts module"
  - "src/learnloop/practice_index/paid_contracts.py"
tags:
  - "docs/module"
  - "architecture/reference"
  - "refactor/active"
  - "layer/domain"
  - "package/learnloop-practice-index"
---

# `learnloop.practice_index.paid_contracts`

> [!info] Generated source reference
> Facts in this note are generated from the Python AST and repository tests, at the commit in [[Reference/_generated|Generated Reference Provenance]]. Purpose and change guidance are conservative inferences from those facts. Regenerate with `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_generate.py`; do not hand-edit generated sections.

Up: [[Reference/Modules/learnloop/practice_index/_package|learnloop.practice_index]] · Root: [[Module Catalog]] · Jump to [[#Public API|API]], [[#Who imports or calls it|callers]], [[#Tests that define behavior|tests]], or [[#Modification guidance|change guidance]].

## Why this module exists

`learnloop.practice_index.paid_contracts` exists within [[Reference/Modules/learnloop/practice_index/_package|learnloop.practice_index]] to own the behavior summarized by its module contract: Opt-in structured contracts for paid calls and their reusable answers.

The authoritative system-level explanation remains in [[Architecture Overview]]; this note records where this source module participates rather than restating those concepts.

^module-purpose

## Source facts

| Fact | Value |
|---|---|
| Source | [src/learnloop/practice_index/paid_contracts.py](../../../../../../src/learnloop/practice_index/paid_contracts.py) |
| Source lines | 42 |
| Owning package | [[Reference/Modules/learnloop/practice_index/_package|learnloop.practice_index]] |
| Architecture layer | `domain` |
| Refactor status | `ACTIVE` |

## Public API

- `validator_contract(name: str, validate: Callable[[Any], Any], requirement: str) -> Contract` ([source](../../../../../../src/learnloop/practice_index/paid_contracts.py), line 19) — Adapt a pure existing validator; transformations remain with the caller.
- `failure(info: ContractFailure) -> Exception` ([source](../../../../../../src/learnloop/practice_index/paid_contracts.py), line 35)

### Explicit exports

`__all__` declares:

- `LastAnswer`
- `defaulted_failure`
- `failure`
- `validator_contract`

## Internal implementation anchors

No private top-level function or class definition is declared in this file.

## Who imports or calls it

> [!note] Static evidence boundary
> “Calls” below means a direct call through a statically imported name that the AST can resolve. Registry, entry-point, reflection, and string-based dispatch can add runtime consumers.

- [[Reference/Modules/learnloop/practice_index/dossiers|learnloop.practice_index.dossiers]] — imports `validator_contract`; statically calls `validator_contract`
- [[Reference/Modules/learnloop/practice_index/listwise|learnloop.practice_index.listwise]] — imports `validator_contract`; statically calls `validator_contract`
- [[Reference/Modules/learnloop/practice_index/paid|learnloop.practice_index.paid]] — imports `module`
- [[Reference/Modules/learnloop/source_retrieval/queries|learnloop.source_retrieval.queries]] — imports `validator_contract`; statically calls `validator_contract`

## Dependencies

### LearnLoop dependencies

- [[Reference/Modules/learnloop/ai/errors|learnloop.ai.errors]] — imports `AIInvalidOutput`, `AITurnTimeout`; calls `AIInvalidOutput`, `AITurnTimeout`
- [[Reference/Modules/learnloop/ai/structured_contracts|learnloop.ai.structured_contracts]] — imports `Contract`, `ContractFailure`, `LastAnswer`, `Predicate`, `contract_of`, `last_answer_or`; calls `Predicate`, `contract_of`, `last_answer_or`

### Platform and third-party dependencies

- Standard library: `collections`, `typing`
- Third party: none imported directly

## Larger workflow participation

Use this module in context through:

- [[Initialize a Vault]]
- [[Start a Learning Cycle]]

Static participation evidence comes from [[Reference/Modules/learnloop/practice_index/dossiers|learnloop.practice_index.dossiers]], [[Reference/Modules/learnloop/practice_index/listwise|learnloop.practice_index.listwise]], [[Reference/Modules/learnloop/practice_index/paid|learnloop.practice_index.paid]], [[Reference/Modules/learnloop/source_retrieval/queries|learnloop.source_retrieval.queries]].

The workflow notes own end-to-end sequencing; this reference owns only the module-level source map, contracts, and change surface.

## Tests that define behavior

No test imports this module directly. These tests exercise a direct production consumer:

- [tests/paid_guard_contract_helpers.py](../../../../../../tests/paid_guard_contract_helpers.py) — imports consumer [[Reference/Modules/learnloop/practice_index/dossiers|learnloop.practice_index.dossiers]]
- [tests/practice_index_find_helpers.py](../../../../../../tests/practice_index_find_helpers.py) — imports consumer [[Reference/Modules/learnloop/practice_index/dossiers|learnloop.practice_index.dossiers]]
- [tests/test_practice_index_adapters.py](../../../../../../tests/test_practice_index_adapters.py) — imports consumer [[Reference/Modules/learnloop/practice_index/dossiers|learnloop.practice_index.dossiers]]
- [tests/test_practice_index_dossiers.py](../../../../../../tests/test_practice_index_dossiers.py) — imports consumer [[Reference/Modules/learnloop/practice_index/dossiers|learnloop.practice_index.dossiers]]
- [tests/test_practice_index_find.py](../../../../../../tests/test_practice_index_find.py) — imports consumer [[Reference/Modules/learnloop/practice_index/dossiers|learnloop.practice_index.dossiers]]
- [tests/test_practice_index_paid.py](../../../../../../tests/test_practice_index_paid.py) — imports consumer [[Reference/Modules/learnloop/practice_index/dossiers|learnloop.practice_index.dossiers]]
- [tests/test_teacher_te6_delayed_check_walk.py](../../../../../../tests/test_teacher_te6_delayed_check_walk.py) — imports consumer [[Reference/Modules/learnloop/practice_index/dossiers|learnloop.practice_index.dossiers]]
- [tests/mcp_world.py](../../../../../../tests/mcp_world.py) — imports consumer [[Reference/Modules/learnloop/practice_index/listwise|learnloop.practice_index.listwise]]
- [tests/test_mcp_c1a_review.py](../../../../../../tests/test_mcp_c1a_review.py) — imports consumer [[Reference/Modules/learnloop/practice_index/listwise|learnloop.practice_index.listwise]]
- [tests/test_source_retrieval_guards.py](../../../../../../tests/test_source_retrieval_guards.py) — imports consumer [[Reference/Modules/learnloop/practice_index/listwise|learnloop.practice_index.listwise]]
- [tests/identity_pins_helpers.py](../../../../../../tests/identity_pins_helpers.py) — imports consumer [[Reference/Modules/learnloop/practice_index/paid|learnloop.practice_index.paid]]
- [tests/path_contract_helpers.py](../../../../../../tests/path_contract_helpers.py) — imports consumer [[Reference/Modules/learnloop/practice_index/paid|learnloop.practice_index.paid]]

## Modification guidance

- Make changes here when the responsibility remains paid contracts within learnloop.practice_index; otherwise move the behavior to its owning boundary.
- Run the directly importing tests below, then the architecture/import-linter checks when imports or public ownership change.
- Treat `__all__` as an intentional compatibility surface and update consumers and documentation when it changes.

### Regeneration and review checklist

1. Modify [src/learnloop/practice_index/paid_contracts.py](../../../../../../src/learnloop/practice_index/paid_contracts.py) and its owning tests.
2. Regenerate [[Module Catalog]] so imports, symbols, source provenance, and test anchors remain current.
3. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_validate.py`.
4. If ownership or workflow behavior changed, update the linked canonical concept or workflow note—not a duplicate explanation here.
