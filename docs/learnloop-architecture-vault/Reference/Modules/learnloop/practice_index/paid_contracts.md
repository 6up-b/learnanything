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
| Source lines | 31 |
| Owning package | [[Reference/Modules/learnloop/practice_index/_package|learnloop.practice_index]] |
| Architecture layer | `domain` |
| Refactor status | `ACTIVE` |

## Public API

- `validated(contract: Contract, validate: Callable[[Any], Any] | None)` ([source](../../../../../../src/learnloop/practice_index/paid_contracts.py), line 12) — Check saved answers before the existing validator can return a usable value.
- `failure(info: ContractFailure) -> Exception` ([source](../../../../../../src/learnloop/practice_index/paid_contracts.py), line 23)

### Explicit exports

`__all__` declares:

- `LastAnswer`
- `defaulted_failure`
- `failure`
- `validated`

## Internal implementation anchors

No private top-level function or class definition is declared in this file.

## Who imports or calls it

> [!note] Static evidence boundary
> “Calls” below means a direct call through a statically imported name that the AST can resolve. Registry, entry-point, reflection, and string-based dispatch can add runtime consumers.

- [[Reference/Modules/learnloop/practice_index/paid|learnloop.practice_index.paid]] — imports `module`; statically calls `validated`

## Dependencies

### LearnLoop dependencies

- [[Reference/Modules/learnloop/ai/errors|learnloop.ai.errors]] — imports `AIInvalidOutput`, `AITurnTimeout`; calls `AIInvalidOutput`, `AITurnTimeout`
- [[Reference/Modules/learnloop/ai/structured_contracts|learnloop.ai.structured_contracts]] — imports `Contract`, `ContractFailure`, `LastAnswer`, `first_failure`, `last_answer_or`; calls `first_failure`, `last_answer_or`

### Platform and third-party dependencies

- Standard library: `collections`, `typing`
- Third party: none imported directly

## Larger workflow participation

Use this module in context through:

- [[Initialize a Vault]]
- [[Start a Learning Cycle]]

Static participation evidence comes from [[Reference/Modules/learnloop/practice_index/paid|learnloop.practice_index.paid]].

The workflow notes own end-to-end sequencing; this reference owns only the module-level source map, contracts, and change surface.

## Tests that define behavior

No test imports this module directly. These tests exercise a direct production consumer:

- [tests/identity_pins_helpers.py](../../../../../../tests/identity_pins_helpers.py) — imports consumer [[Reference/Modules/learnloop/practice_index/paid|learnloop.practice_index.paid]]
- [tests/mcp_world.py](../../../../../../tests/mcp_world.py) — imports consumer [[Reference/Modules/learnloop/practice_index/paid|learnloop.practice_index.paid]]
- [tests/path_contract_helpers.py](../../../../../../tests/path_contract_helpers.py) — imports consumer [[Reference/Modules/learnloop/practice_index/paid|learnloop.practice_index.paid]]
- [tests/test_ad1_codex_rereview_fixes.py](../../../../../../tests/test_ad1_codex_rereview_fixes.py) — imports consumer [[Reference/Modules/learnloop/practice_index/paid|learnloop.practice_index.paid]]
- [tests/test_ad1_fix_round5.py](../../../../../../tests/test_ad1_fix_round5.py) — imports consumer [[Reference/Modules/learnloop/practice_index/paid|learnloop.practice_index.paid]]
- [tests/test_ad23_t1_routes.py](../../../../../../tests/test_ad23_t1_routes.py) — imports consumer [[Reference/Modules/learnloop/practice_index/paid|learnloop.practice_index.paid]]
- [tests/test_ad2_model.py](../../../../../../tests/test_ad2_model.py) — imports consumer [[Reference/Modules/learnloop/practice_index/paid|learnloop.practice_index.paid]]
- [tests/test_approach_maps.py](../../../../../../tests/test_approach_maps.py) — imports consumer [[Reference/Modules/learnloop/practice_index/paid|learnloop.practice_index.paid]]
- [tests/test_chatgpt_plan_provider.py](../../../../../../tests/test_chatgpt_plan_provider.py) — imports consumer [[Reference/Modules/learnloop/practice_index/paid|learnloop.practice_index.paid]]
- [tests/test_compare_contracts.py](../../../../../../tests/test_compare_contracts.py) — imports consumer [[Reference/Modules/learnloop/practice_index/paid|learnloop.practice_index.paid]]
- [tests/test_curriculum_c1_round5_followups.py](../../../../../../tests/test_curriculum_c1_round5_followups.py) — imports consumer [[Reference/Modules/learnloop/practice_index/paid|learnloop.practice_index.paid]]
- [tests/test_e0_review_round5.py](../../../../../../tests/test_e0_review_round5.py) — imports consumer [[Reference/Modules/learnloop/practice_index/paid|learnloop.practice_index.paid]]

## Modification guidance

- Make changes here when the responsibility remains paid contracts within learnloop.practice_index; otherwise move the behavior to its owning boundary.
- Run the directly importing tests below, then the architecture/import-linter checks when imports or public ownership change.
- Treat `__all__` as an intentional compatibility surface and update consumers and documentation when it changes.

### Regeneration and review checklist

1. Modify [src/learnloop/practice_index/paid_contracts.py](../../../../../../src/learnloop/practice_index/paid_contracts.py) and its owning tests.
2. Regenerate [[Module Catalog]] so imports, symbols, source provenance, and test anchors remain current.
3. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_validate.py`.
4. If ownership or workflow behavior changed, update the linked canonical concept or workflow note—not a duplicate explanation here.
