---
title: "learnloop.figures.overlay_step"
type: "module-reference"
status: "current"
refactor_status: "ACTIVE"
version: "1.0.0"
source_path: "src/learnloop/figures/overlay_step.py"
source_paths:
  - "src/learnloop/figures/overlay_step.py"
generated: true
generated_at: "2026-11-02"
package: "learnloop.figures"
layer: "domain"
concepts:
  - "Architecture Overview"
workflows:
  - "Initialize a Vault"
  - "Start a Learning Cycle"
aliases:
  - "learnloop.figures.overlay_step module"
  - "src/learnloop/figures/overlay_step.py"
tags:
  - "docs/module"
  - "architecture/reference"
  - "refactor/active"
  - "layer/domain"
  - "package/learnloop-figures"
---

# `learnloop.figures.overlay_step`

> [!info] Generated source reference
> Facts in this note are generated from the Python AST and repository tests, at the commit in [[Reference/_generated|Generated Reference Provenance]]. Purpose and change guidance are conservative inferences from those facts. Regenerate with `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_generate.py`; do not hand-edit generated sections.

Up: [[Reference/Modules/learnloop/figures/_package|learnloop.figures]] · Root: [[Module Catalog]] · Jump to [[#Public API|API]], [[#Who imports or calls it|callers]], [[#Tests that define behavior|tests]], or [[#Modification guidance|change guidance]].

## Why this module exists

`learnloop.figures.overlay_step` exists within [[Reference/Modules/learnloop/figures/_package|learnloop.figures]] to own the behavior summarized by its module contract: Companion "Test My Step" learner overlay for Show Me / Marimo figures (WB3 DA8).

The authoritative system-level explanation remains in [[Architecture Overview]]; this note records where this source module participates rather than restating those concepts.

^module-purpose

## Source facts

| Fact | Value |
|---|---|
| Source | [src/learnloop/figures/overlay_step.py](../../../../../../src/learnloop/figures/overlay_step.py) |
| Source lines | 175 |
| Owning package | [[Reference/Modules/learnloop/figures/_package|learnloop.figures]] |
| Architecture layer | `domain` |
| Refactor status | `ACTIVE` |

## Public API

- `class OverlayStepError(ValueError)` ([source](../../../../../../src/learnloop/figures/overlay_step.py), line 29) — Raised when a learner step expression or parameter override cannot be plotted.
- `build_learner_step_overlay(expression_or_params: str | Mapping[str, Any], figure_spec: F.CompiledFigure | Mapping[str, Any] | str, *, label: str='Your step', panel_index: int=0, parameters: Mapping[str, float] | None=None) -> dict[str, Any]` ([source](../../../../../../src/learnloop/figures/overlay_step.py), line 70) — Produce an amber-dashed overlay series for a learner's expression or parameter estimate.

### Module constants

- `AMBER_DASHED_STYLE` ([src/learnloop/figures/overlay_step.py](../../../../../../src/learnloop/figures/overlay_step.py), line 20)

### Explicit exports

`__all__` declares:

- `AMBER_DASHED_STYLE`
- `OverlayStepError`
- `build_learner_step_overlay`

## Internal implementation anchors

- `_compile_figure(figure_spec: F.CompiledFigure | Mapping[str, Any] | str) -> F.CompiledFigure` ([source](../../../../../../src/learnloop/figures/overlay_step.py), line 33)
- `_resolve_target_panel(compiled: F.CompiledFigure, panel_index: int) -> tuple[int, F.CompiledPanel]` ([source](../../../../../../src/learnloop/figures/overlay_step.py), line 42)
- `_sample_expression(node: G.Node, *, var_name: str, xs: list[float], env: Mapping[str, float], definitions: Mapping[str, G.Node]) -> list[float | None]` ([source](../../../../../../src/learnloop/figures/overlay_step.py), line 53)

## Who imports or calls it

> [!note] Static evidence boundary
> “Calls” below means a direct call through a statically imported name that the AST can resolve. Registry, entry-point, reflection, and string-based dispatch can add runtime consumers.

- [[Reference/Modules/learnloop_sidecar/handlers/adherence|learnloop_sidecar.handlers.adherence]] — imports `OverlayStepError`, `build_learner_step_overlay`; statically calls `build_learner_step_overlay`

## Dependencies

### LearnLoop dependencies

- [[Reference/Modules/learnloop/figures/grammar|learnloop.figures.grammar]] — imports `module`; calls `canonical`, `check_names`, `evaluate`, `parse`
- [[Reference/Modules/learnloop/figures/spec|learnloop.figures.spec]] — imports `module`; calls `bar_ks`, `expanded_free`, `parse_spec`, `plot_xs`

### Platform and third-party dependencies

- Standard library: `__future__`, `collections`, `math`, `typing`, `uuid`
- Third party: none imported directly

## Larger workflow participation

Use this module in context through:

- [[Initialize a Vault]]
- [[Start a Learning Cycle]]

Static participation evidence comes from [[Reference/Modules/learnloop_sidecar/handlers/adherence|learnloop_sidecar.handlers.adherence]].

The workflow notes own end-to-end sequencing; this reference owns only the module-level source map, contracts, and change surface.

## Tests that define behavior

- [tests/test_wb3_adherence_and_practice.py](../../../../../../tests/test_wb3_adherence_and_practice.py) — direct import
  - `test_figure_overlay_learner_step_expression_and_params`

## Modification guidance

- Make changes here when the responsibility remains overlay step within learnloop.figures; otherwise move the behavior to its owning boundary.
- Run the directly importing tests below, then the architecture/import-linter checks when imports or public ownership change.
- Treat `__all__` as an intentional compatibility surface and update consumers and documentation when it changes.

### Regeneration and review checklist

1. Modify [src/learnloop/figures/overlay_step.py](../../../../../../src/learnloop/figures/overlay_step.py) and its owning tests.
2. Regenerate [[Module Catalog]] so imports, symbols, source provenance, and test anchors remain current.
3. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_validate.py`.
4. If ownership or workflow behavior changed, update the linked canonical concept or workflow note—not a duplicate explanation here.
