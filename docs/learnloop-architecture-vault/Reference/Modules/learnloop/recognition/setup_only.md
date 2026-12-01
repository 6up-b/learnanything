---
title: "learnloop.recognition.setup_only"
type: "module-reference"
status: "current"
refactor_status: "ACTIVE"
version: "1.0.0"
source_path: "src/learnloop/recognition/setup_only.py"
source_paths:
  - "src/learnloop/recognition/setup_only.py"
generated: true
generated_at: "2026-11-02"
package: "learnloop.recognition"
layer: "domain"
concepts:
  - "Architecture Overview"
workflows:
  - "Initialize a Vault"
  - "Start a Learning Cycle"
aliases:
  - "learnloop.recognition.setup_only module"
  - "src/learnloop/recognition/setup_only.py"
tags:
  - "docs/module"
  - "architecture/reference"
  - "refactor/active"
  - "layer/domain"
  - "package/learnloop-recognition"
---

# `learnloop.recognition.setup_only`

> [!info] Generated source reference
> Facts in this note are generated from the Python AST and repository tests, at the commit in [[Reference/_generated|Generated Reference Provenance]]. Purpose and change guidance are conservative inferences from those facts. Regenerate with `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_generate.py`; do not hand-edit generated sections.

Up: [[Reference/Modules/learnloop/recognition/_package|learnloop.recognition]] · Root: [[Module Catalog]] · Jump to [[#Public API|API]], [[#Who imports or calls it|callers]], [[#Tests that define behavior|tests]], or [[#Modification guidance|change guidance]].

## Why this module exists

`learnloop.recognition.setup_only` exists within [[Reference/Modules/learnloop/recognition/_package|learnloop.recognition]] to own the behavior summarized by its module contract: RE3 ``setup_only`` / First-Move Only micro-drill builder (WB3 DA6).

The authoritative system-level explanation remains in [[Architecture Overview]]; this note records where this source module participates rather than restating those concepts.

^module-purpose

## Source facts

| Fact | Value |
|---|---|
| Source | [src/learnloop/recognition/setup_only.py](../../../../../../src/learnloop/recognition/setup_only.py) |
| Source lines | 124 |
| Owning package | [[Reference/Modules/learnloop/recognition/_package|learnloop.recognition]] |
| Architecture layer | `domain` |
| Refactor status | `ACTIVE` |

## Public API

- `build_setup_only_prompt(*, practice_item_id: str, concept: str, source_problem: str, focus: Literal['problem_setup', 'boundary_conditions', 'first_move']='first_move', friendly_numbers: dict[str, int | float | str] | None=None, estimated_seconds: int=DEFAULT_ESTIMATED_SECONDS) -> dict[str, Any]` ([source](../../../../../../src/learnloop/recognition/setup_only.py), line 49) — Build a pen-free 45–90s ``RE3`` ``setup_only`` micro-drill prompt.
- `format_setup_only_grader_input(drill: dict[str, Any], learner_answer_md: str) -> dict[str, Any]` ([source](../../../../../../src/learnloop/recognition/setup_only.py), line 94) — Format a strictly blind-grader payload for a ``setup_only`` micro-drill.

### Module constants

- `TEMPLATE_KIND` ([src/learnloop/recognition/setup_only.py](../../../../../../src/learnloop/recognition/setup_only.py), line 12)
- `SETUP_ONLY_FOCUSES` ([src/learnloop/recognition/setup_only.py](../../../../../../src/learnloop/recognition/setup_only.py), line 13)
- `DEFAULT_ESTIMATED_SECONDS` ([src/learnloop/recognition/setup_only.py](../../../../../../src/learnloop/recognition/setup_only.py), line 14)
- `MIN_ESTIMATED_SECONDS` ([src/learnloop/recognition/setup_only.py](../../../../../../src/learnloop/recognition/setup_only.py), line 15)
- `MAX_ESTIMATED_SECONDS` ([src/learnloop/recognition/setup_only.py](../../../../../../src/learnloop/recognition/setup_only.py), line 16)
- `_FOCUS_INSTRUCTIONS` ([src/learnloop/recognition/setup_only.py](../../../../../../src/learnloop/recognition/setup_only.py), line 18)
- `_FOCUS_RUBRIC` ([src/learnloop/recognition/setup_only.py](../../../../../../src/learnloop/recognition/setup_only.py), line 33)

### Explicit exports

`__all__` declares:

- `DEFAULT_ESTIMATED_SECONDS`
- `MAX_ESTIMATED_SECONDS`
- `MIN_ESTIMATED_SECONDS`
- `SETUP_ONLY_FOCUSES`
- `TEMPLATE_KIND`
- `build_setup_only_prompt`
- `format_setup_only_grader_input`

## Internal implementation anchors

No private top-level function or class definition is declared in this file.

## Who imports or calls it

> [!note] Static evidence boundary
> “Calls” below means a direct call through a statically imported name that the AST can resolve. Registry, entry-point, reflection, and string-based dispatch can add runtime consumers.

- [[Reference/Modules/learnloop/daily_plan/adherence/ignition|learnloop.daily_plan.adherence.ignition]] — imports `build_setup_only_prompt`; statically calls `build_setup_only_prompt`

## Dependencies

### LearnLoop dependencies

No internal Python dependency was found by static analysis.

### Platform and third-party dependencies

- Standard library: `__future__`, `typing`
- Third party: none imported directly

## Larger workflow participation

Use this module in context through:

- [[Initialize a Vault]]
- [[Start a Learning Cycle]]

Static participation evidence comes from [[Reference/Modules/learnloop/daily_plan/adherence/ignition|learnloop.daily_plan.adherence.ignition]].

The workflow notes own end-to-end sequencing; this reference owns only the module-level source map, contracts, and change surface.

## Tests that define behavior

- [tests/test_wb3_adherence_and_practice.py](../../../../../../tests/test_wb3_adherence_and_practice.py) — direct import
  - `test_re3_setup_only_prompt_and_blind_grader_input`

## Modification guidance

- Make changes here when the responsibility remains setup only within learnloop.recognition; otherwise move the behavior to its owning boundary.
- Run the directly importing tests below, then the architecture/import-linter checks when imports or public ownership change.
- Treat `__all__` as an intentional compatibility surface and update consumers and documentation when it changes.

### Regeneration and review checklist

1. Modify [src/learnloop/recognition/setup_only.py](../../../../../../src/learnloop/recognition/setup_only.py) and its owning tests.
2. Regenerate [[Module Catalog]] so imports, symbols, source provenance, and test anchors remain current.
3. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_validate.py`.
4. If ownership or workflow behavior changed, update the linked canonical concept or workflow note—not a duplicate explanation here.
