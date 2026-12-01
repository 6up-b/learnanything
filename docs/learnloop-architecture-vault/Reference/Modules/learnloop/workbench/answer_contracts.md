---
title: "learnloop.workbench.answer_contracts"
type: "module-reference"
status: "current"
refactor_status: "ACTIVE"
version: "1.0.0"
source_path: "src/learnloop/workbench/answer_contracts.py"
source_paths:
  - "src/learnloop/workbench/answer_contracts.py"
generated: true
generated_at: "2026-11-02"
package: "learnloop.workbench"
layer: "domain"
concepts:
  - "Architecture Overview"
workflows:
  - "Initialize a Vault"
  - "Start a Learning Cycle"
aliases:
  - "learnloop.workbench.answer_contracts module"
  - "src/learnloop/workbench/answer_contracts.py"
tags:
  - "docs/module"
  - "architecture/reference"
  - "refactor/active"
  - "layer/domain"
  - "package/learnloop-workbench"
---

# `learnloop.workbench.answer_contracts`

> [!info] Generated source reference
> Facts in this note are generated from the Python AST and repository tests, at the commit in [[Reference/_generated|Generated Reference Provenance]]. Purpose and change guidance are conservative inferences from those facts. Regenerate with `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_generate.py`; do not hand-edit generated sections.

Up: [[Reference/Modules/learnloop/workbench/_package|learnloop.workbench]] · Root: [[Module Catalog]] · Jump to [[#Public API|API]], [[#Who imports or calls it|callers]], [[#Tests that define behavior|tests]], or [[#Modification guidance|change guidance]].

## Why this module exists

`learnloop.workbench.answer_contracts` exists within [[Reference/Modules/learnloop/workbench/_package|learnloop.workbench]] to own the behavior summarized by its module contract: Coverage obligations independent of workbench verdict and safety checks.

The authoritative system-level explanation remains in [[Architecture Overview]]; this note records where this source module participates rather than restating those concepts.

^module-purpose

## Source facts

| Fact | Value |
|---|---|
| Source | [src/learnloop/workbench/answer_contracts.py](../../../../../../src/learnloop/workbench/answer_contracts.py) |
| Source lines | 17 |
| Owning package | [[Reference/Modules/learnloop/workbench/_package|learnloop.workbench]] |
| Architecture layer | `domain` |
| Refactor status | `ACTIVE` |

## Public API

- `check_contract(steps)` ([source](../../../../../../src/learnloop/workbench/answer_contracts.py), line 6)

### Module constants

- `METHOD_COMPARISON_CONTRACT` ([src/learnloop/workbench/answer_contracts.py](../../../../../../src/learnloop/workbench/answer_contracts.py), line 17)

## Internal implementation anchors

No private top-level function or class definition is declared in this file.

## Who imports or calls it

> [!note] Static evidence boundary
> “Calls” below means a direct call through a statically imported name that the AST can resolve. Registry, entry-point, reflection, and string-based dispatch can add runtime consumers.

- [[Reference/Modules/learnloop/workbench/check|learnloop.workbench.check]] — imports `check_contract`; statically calls `check_contract`
- [[Reference/Modules/learnloop/workbench/compare_methods|learnloop.workbench.compare_methods]] — imports `METHOD_COMPARISON_CONTRACT`

## Dependencies

### LearnLoop dependencies

- [[Reference/Modules/learnloop/ai/structured_contracts|learnloop.ai.structured_contracts]] — imports `Predicate`, `contract_of`; calls `Predicate`, `contract_of`

### Platform and third-party dependencies

- Standard library: none imported directly
- Third party: none imported directly

## Larger workflow participation

Use this module in context through:

- [[Initialize a Vault]]
- [[Start a Learning Cycle]]

Static participation evidence comes from [[Reference/Modules/learnloop/workbench/check|learnloop.workbench.check]], [[Reference/Modules/learnloop/workbench/compare_methods|learnloop.workbench.compare_methods]].

The workflow notes own end-to-end sequencing; this reference owns only the module-level source map, contracts, and change surface.

## Tests that define behavior

- [tests/test_compare_contracts.py](../../../../../../tests/test_compare_contracts.py) — direct import
  - `test_coverage_checks_preserve_honest_negative_answers_and_local_filtering`
  - `test_method_comparison_has_no_invented_difference_obligation`
  - `test_subscription_schema_repair_keeps_its_own_slot_at_session_cap`
  - `test_workbench_accounting_identity_and_receipt_recovery`
  - `test_workbench_invalid_checkpoint_and_completed_receipt_are_not_reused`

## Modification guidance

- Make changes here when the responsibility remains answer contracts within learnloop.workbench; otherwise move the behavior to its owning boundary.
- Run the directly importing tests below, then the architecture/import-linter checks when imports or public ownership change.

### Regeneration and review checklist

1. Modify [src/learnloop/workbench/answer_contracts.py](../../../../../../src/learnloop/workbench/answer_contracts.py) and its owning tests.
2. Regenerate [[Module Catalog]] so imports, symbols, source provenance, and test anchors remain current.
3. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_validate.py`.
4. If ownership or workflow behavior changed, update the linked canonical concept or workflow note—not a duplicate explanation here.
