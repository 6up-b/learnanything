---
title: "learnloop.notebook_authoring.layout_probe"
type: "module-reference"
status: "current"
refactor_status: "ACTIVE"
version: "1.0.0"
source_path: "src/learnloop/notebook_authoring/layout_probe.py"
source_paths:
  - "src/learnloop/notebook_authoring/layout_probe.py"
generated: true
generated_at: "2026-11-02"
package: "learnloop.notebook_authoring"
layer: "domain"
concepts:
  - "Architecture Overview"
workflows:
  - "Initialize a Vault"
  - "Start a Learning Cycle"
aliases:
  - "learnloop.notebook_authoring.layout_probe module"
  - "src/learnloop/notebook_authoring/layout_probe.py"
tags:
  - "docs/module"
  - "architecture/reference"
  - "refactor/active"
  - "layer/domain"
  - "package/learnloop-notebook-authoring"
---

# `learnloop.notebook_authoring.layout_probe`

> [!info] Generated source reference
> Facts in this note are generated from the Python AST and repository tests, at the commit in [[Reference/_generated|Generated Reference Provenance]]. Purpose and change guidance are conservative inferences from those facts. Regenerate with `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_generate.py`; do not hand-edit generated sections.

Up: [[Reference/Modules/learnloop/notebook_authoring/_package|learnloop.notebook_authoring]] · Root: [[Module Catalog]] · Jump to [[#Public API|API]], [[#Who imports or calls it|callers]], [[#Tests that define behavior|tests]], or [[#Modification guidance|change guidance]].

## Why this module exists

`learnloop.notebook_authoring.layout_probe` exists within [[Reference/Modules/learnloop/notebook_authoring/_package|learnloop.notebook_authoring]] to own the behavior summarized by its module contract: What the layout check measures in a rendered notebook page (spec §11.5 layer 1), as the script the page runs.

The authoritative system-level explanation remains in [[Architecture Overview]]; this note records where this source module participates rather than restating those concepts.

^module-purpose

## Source facts

| Fact | Value |
|---|---|
| Source | [src/learnloop/notebook_authoring/layout_probe.py](../../../../../../src/learnloop/notebook_authoring/layout_probe.py) |
| Source lines | 488 |
| Owning package | [[Reference/Modules/learnloop/notebook_authoring/_package|learnloop.notebook_authoring]] |
| Architecture layer | `domain` |
| Refactor status | `ACTIVE` |

## Public API

- `marimo_page_problems() -> list[str]` ([source](../../../../../../src/learnloop/notebook_authoring/layout_probe.py), line 45) — Every page fact above that the installed marimo's frontend no longer has; empty when all hold.

### Module constants

- `VIEWPORT` ([src/learnloop/notebook_authoring/layout_probe.py](../../../../../../src/learnloop/notebook_authoring/layout_probe.py), line 36)
- `CELL_ATTRIBUTE` ([src/learnloop/notebook_authoring/layout_probe.py](../../../../../../src/learnloop/notebook_authoring/layout_probe.py), line 40)
- `OUTPUT_CLASS` ([src/learnloop/notebook_authoring/layout_probe.py](../../../../../../src/learnloop/notebook_authoring/layout_probe.py), line 41)
- `KATEX_DISPLAY_CLASS` ([src/learnloop/notebook_authoring/layout_probe.py](../../../../../../src/learnloop/notebook_authoring/layout_probe.py), line 42)
- `CANDIDATES_PER_KIND` ([src/learnloop/notebook_authoring/layout_probe.py](../../../../../../src/learnloop/notebook_authoring/layout_probe.py), line 70)
- `PROBE` ([src/learnloop/notebook_authoring/layout_probe.py](../../../../../../src/learnloop/notebook_authoring/layout_probe.py), line 72)

## Internal implementation anchors

No private top-level function or class definition is declared in this file.

## Who imports or calls it

> [!note] Static evidence boundary
> “Calls” below means a direct call through a statically imported name that the AST can resolve. Registry, entry-point, reflection, and string-based dispatch can add runtime consumers.

- [[Reference/Modules/learnloop/cli/notebook|learnloop.cli.notebook]] — imports `module`
- [[Reference/Modules/learnloop/notebook_authoring/layout_record|learnloop.notebook_authoring.layout_record]] — imports `module`

## Dependencies

### LearnLoop dependencies

No internal Python dependency was found by static analysis.

### Platform and third-party dependencies

- Standard library: `__future__`, `importlib`
- Third party: none imported directly

## Larger workflow participation

Use this module in context through:

- [[Initialize a Vault]]
- [[Start a Learning Cycle]]

Static participation evidence comes from [[Reference/Modules/learnloop/cli/notebook|learnloop.cli.notebook]], [[Reference/Modules/learnloop/notebook_authoring/layout_record|learnloop.notebook_authoring.layout_record]].

The workflow notes own end-to-end sequencing; this reference owns only the module-level source map, contracts, and change surface.

## Tests that define behavior

- [tests/test_notebook_layout.py](../../../../../../tests/test_notebook_layout.py) — direct import
  - `test_the_probe_keys_on_what_the_pinned_marimos_page_has`
- [tests/test_notebook_layout_browser.py](../../../../../../tests/test_notebook_layout_browser.py) — direct import
  - `test_a_measurement_that_never_returns_is_an_error_within_the_hosts_deadline`
  - `test_a_page_that_never_settles_is_measured_as_unsettled_within_its_budget`
  - `test_a_real_finding_behind_more_covered_candidates_than_the_cap_is_still_found`
  - `test_no_frame_of_the_page_can_start_webrtc_and_nothing_reaches_a_loopback_listener`

## Modification guidance

- Make changes here when the responsibility remains layout probe within learnloop.notebook_authoring; otherwise move the behavior to its owning boundary.
- Run the directly importing tests below, then the architecture/import-linter checks when imports or public ownership change.

### Regeneration and review checklist

1. Modify [src/learnloop/notebook_authoring/layout_probe.py](../../../../../../src/learnloop/notebook_authoring/layout_probe.py) and its owning tests.
2. Regenerate [[Module Catalog]] so imports, symbols, source provenance, and test anchors remain current.
3. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_validate.py`.
4. If ownership or workflow behavior changed, update the linked canonical concept or workflow note—not a duplicate explanation here.
