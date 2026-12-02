---
title: "learnloop.daily_plan.router_answer_contracts"
type: "module-reference"
status: "current"
refactor_status: "ACTIVE"
version: "1.0.0"
source_path: "src/learnloop/daily_plan/router_answer_contracts.py"
source_paths:
  - "src/learnloop/daily_plan/router_answer_contracts.py"
generated: true
generated_at: "2026-11-02"
package: "learnloop.daily_plan"
layer: "domain"
concepts:
  - "Architecture Overview"
workflows:
  - "Initialize a Vault"
  - "Start a Learning Cycle"
aliases:
  - "learnloop.daily_plan.router_answer_contracts module"
  - "src/learnloop/daily_plan/router_answer_contracts.py"
tags:
  - "docs/module"
  - "architecture/reference"
  - "refactor/active"
  - "layer/domain"
  - "package/learnloop-daily-plan"
---

# `learnloop.daily_plan.router_answer_contracts`

> [!info] Generated source reference
> Facts in this note are generated from the Python AST and repository tests, at the commit in [[Reference/_generated|Generated Reference Provenance]]. Purpose and change guidance are conservative inferences from those facts. Regenerate with `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_generate.py`; do not hand-edit generated sections.

Up: [[Reference/Modules/learnloop/daily_plan/_package|learnloop.daily_plan]] · Root: [[Module Catalog]] · Jump to [[#Public API|API]], [[#Who imports or calls it|callers]], [[#Tests that define behavior|tests]], or [[#Modification guidance|change guidance]].

## Why this module exists

`learnloop.daily_plan.router_answer_contracts` exists within [[Reference/Modules/learnloop/daily_plan/_package|learnloop.daily_plan]] to own the behavior summarized by its module contract: The router's existing answer parsers as request-local completeness checks.

The authoritative system-level explanation remains in [[Architecture Overview]]; this note records where this source module participates rather than restating those concepts.

^module-purpose

## Source facts

| Fact | Value |
|---|---|
| Source | [src/learnloop/daily_plan/router_answer_contracts.py](../../../../../../src/learnloop/daily_plan/router_answer_contracts.py) |
| Source lines | 59 |
| Owning package | [[Reference/Modules/learnloop/daily_plan/_package|learnloop.daily_plan]] |
| Architecture layer | `domain` |
| Refactor status | `ACTIVE` |

## Public API

- `answer_contract(request, parse=None)` ([source](../../../../../../src/learnloop/daily_plan/router_answer_contracts.py), line 18) — The caller's own parser as the predicate: a correction is asked for exactly what that parser refuses.
- `readmission(vault, repository, request)` ([source](../../../../../../src/learnloop/daily_plan/router_answer_contracts.py), line 52) — The correction's protection check (``learner_protection.readmission``) over the past work the card shows: read only on an admitted call, the one kind that may send a correction.

## Internal implementation anchors

- `_schema_parser(answer, request)` ([source](../../../../../../src/learnloop/daily_plan/router_answer_contracts.py), line 7)
- `_failure(info)` ([source](../../../../../../src/learnloop/daily_plan/router_answer_contracts.py), line 39)

## Who imports or calls it

> [!note] Static evidence boundary
> “Calls” below means a direct call through a statically imported name that the AST can resolve. Registry, entry-point, reflection, and string-based dispatch can add runtime consumers.

- [[Reference/Modules/learnloop/daily_plan/router_runtime|learnloop.daily_plan.router_runtime]] — imports `answer_contract`, `answer_failure`, `readmission`; statically calls `answer_contract`, `readmission`

## Dependencies

### LearnLoop dependencies

- [[Reference/Modules/learnloop/ai/errors|learnloop.ai.errors]] — imports `AIInvalidOutput`, `AITurnTimeout`; calls `AIInvalidOutput`, `AITurnTimeout`
- [[Reference/Modules/learnloop/ai/structured_contracts|learnloop.ai.structured_contracts]] — imports `Predicate`, `contract_of`, `last_answer_or`; calls `Predicate`, `contract_of`, `last_answer_or`
- [[Reference/Modules/learnloop/learner_protection|learnloop.learner_protection]] — imports `module`; calls `readmission`
- [[Reference/Modules/learnloop/router/requests|learnloop.router.requests]] — imports `module`; calls `RouterResponseInvalid`, `parse_llm_choice`, `parse_llm_policy`, `parse_llm_policy_restraint`, `parse_llm_restraint`

### Platform and third-party dependencies

- Standard library: none imported directly
- Third party: none imported directly

## Larger workflow participation

Use this module in context through:

- [[Initialize a Vault]]
- [[Start a Learning Cycle]]

Static participation evidence comes from [[Reference/Modules/learnloop/daily_plan/router_runtime|learnloop.daily_plan.router_runtime]].

The workflow notes own end-to-end sequencing; this reference owns only the module-level source map, contracts, and change surface.

## Tests that define behavior

- [tests/test_router_answer_contracts.py](../../../../../../tests/test_router_answer_contracts.py) — direct import
  - `test_the_contract_is_the_callers_own_parser`

## Modification guidance

- Make changes here when the responsibility remains router answer contracts within learnloop.daily_plan; otherwise move the behavior to its owning boundary.
- Run the directly importing tests below, then the architecture/import-linter checks when imports or public ownership change.

### Regeneration and review checklist

1. Modify [src/learnloop/daily_plan/router_answer_contracts.py](../../../../../../src/learnloop/daily_plan/router_answer_contracts.py) and its owning tests.
2. Regenerate [[Module Catalog]] so imports, symbols, source provenance, and test anchors remain current.
3. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_validate.py`.
4. If ownership or workflow behavior changed, update the linked canonical concept or workflow note—not a duplicate explanation here.
