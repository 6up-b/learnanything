---
title: "learnloop.notebook_authoring.scratch"
type: "module-reference"
status: "current"
refactor_status: "ACTIVE"
version: "1.0.0"
source_path: "src/learnloop/notebook_authoring/scratch.py"
source_paths:
  - "src/learnloop/notebook_authoring/scratch.py"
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
  - "learnloop.notebook_authoring.scratch module"
  - "src/learnloop/notebook_authoring/scratch.py"
tags:
  - "docs/module"
  - "architecture/reference"
  - "refactor/active"
  - "layer/domain"
  - "package/learnloop-notebook-authoring"
---

# `learnloop.notebook_authoring.scratch`

> [!info] Generated source reference
> Facts in this note are generated from the Python AST and repository tests, at the commit in [[Reference/_generated|Generated Reference Provenance]]. Purpose and change guidance are conservative inferences from those facts. Regenerate with `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_generate.py`; do not hand-edit generated sections.

Up: [[Reference/Modules/learnloop/notebook_authoring/_package|learnloop.notebook_authoring]] · Root: [[Module Catalog]] · Jump to [[#Public API|API]], [[#Who imports or calls it|callers]], [[#Tests that define behavior|tests]], or [[#Modification guidance|change guidance]].

## Why this module exists

`learnloop.notebook_authoring.scratch` exists within [[Reference/Modules/learnloop/notebook_authoring/_package|learnloop.notebook_authoring]] to own the behavior summarized by its module contract: Descriptor-relative operations on an explicitly supplied job directory.

The authoritative system-level explanation remains in [[Architecture Overview]]; this note records where this source module participates rather than restating those concepts.

^module-purpose

## Source facts

| Fact | Value |
|---|---|
| Source | [src/learnloop/notebook_authoring/scratch.py](../../../../../../src/learnloop/notebook_authoring/scratch.py) |
| Source lines | 27 |
| Owning package | [[Reference/Modules/learnloop/notebook_authoring/_package|learnloop.notebook_authoring]] |
| Architecture layer | `domain` |
| Refactor status | `ACTIVE` |

## Public API

- `directory_fd(path: Path, *, create: bool=False)` ([source](../../../../../../src/learnloop/notebook_authoring/scratch.py), line 8)

## Internal implementation anchors

No private top-level function or class definition is declared in this file.

## Who imports or calls it

> [!note] Static evidence boundary
> “Calls” below means a direct call through a statically imported name that the AST can resolve. Registry, entry-point, reflection, and string-based dispatch can add runtime consumers.

- [[Reference/Modules/learnloop/notebook_authoring/catalog|learnloop.notebook_authoring.catalog]] — imports `directory_fd`; statically calls `directory_fd`
- [[Reference/Modules/learnloop/notebook_authoring/cell_writer|learnloop.notebook_authoring.cell_writer]] — imports `directory_fd`; statically calls `directory_fd`
- [[Reference/Modules/learnloop/notebook_authoring/check|learnloop.notebook_authoring.check]] — imports `directory_fd`; statically calls `directory_fd`
- [[Reference/Modules/learnloop/notebook_authoring/contract_check|learnloop.notebook_authoring.contract_check]] — imports `directory_fd`; statically calls `directory_fd`
- [[Reference/Modules/learnloop/notebook_authoring/layout_check|learnloop.notebook_authoring.layout_check]] — imports `directory_fd`; statically calls `directory_fd`
- [[Reference/Modules/learnloop/notebook_authoring/run_check|learnloop.notebook_authoring.run_check]] — imports `directory_fd`; statically calls `directory_fd`

## Dependencies

### LearnLoop dependencies

No internal Python dependency was found by static analysis.

### Platform and third-party dependencies

- Standard library: `contextlib`, `os`, `pathlib`
- Third party: none imported directly

## Larger workflow participation

Use this module in context through:

- [[Initialize a Vault]]
- [[Start a Learning Cycle]]

Static participation evidence comes from [[Reference/Modules/learnloop/notebook_authoring/catalog|learnloop.notebook_authoring.catalog]], [[Reference/Modules/learnloop/notebook_authoring/cell_writer|learnloop.notebook_authoring.cell_writer]], [[Reference/Modules/learnloop/notebook_authoring/check|learnloop.notebook_authoring.check]], [[Reference/Modules/learnloop/notebook_authoring/contract_check|learnloop.notebook_authoring.contract_check]], [[Reference/Modules/learnloop/notebook_authoring/layout_check|learnloop.notebook_authoring.layout_check]] and 1 more.

The workflow notes own end-to-end sequencing; this reference owns only the module-level source map, contracts, and change surface.

## Tests that define behavior

No test imports this module directly. These tests exercise a direct production consumer:

- [tests/test_notebook_catalog.py](../../../../../../tests/test_notebook_catalog.py) — imports consumer [[Reference/Modules/learnloop/notebook_authoring/catalog|learnloop.notebook_authoring.catalog]]
- [tests/test_notebook_run_sandbox.py](../../../../../../tests/test_notebook_run_sandbox.py) — imports consumer [[Reference/Modules/learnloop/notebook_authoring/catalog|learnloop.notebook_authoring.catalog]]
- [tests/test_notebook_cell_writer.py](../../../../../../tests/test_notebook_cell_writer.py) — imports consumer [[Reference/Modules/learnloop/notebook_authoring/cell_writer|learnloop.notebook_authoring.cell_writer]]
- [tests/test_notebook_contract.py](../../../../../../tests/test_notebook_contract.py) — imports consumer [[Reference/Modules/learnloop/notebook_authoring/cell_writer|learnloop.notebook_authoring.cell_writer]]
- [tests/test_notebook_run.py](../../../../../../tests/test_notebook_run.py) — imports consumer [[Reference/Modules/learnloop/notebook_authoring/check|learnloop.notebook_authoring.check]]
- [tests/test_notebook_layout.py](../../../../../../tests/test_notebook_layout.py) — imports consumer [[Reference/Modules/learnloop/notebook_authoring/layout_check|learnloop.notebook_authoring.layout_check]]

## Modification guidance

- Make changes here when the responsibility remains scratch within learnloop.notebook_authoring; otherwise move the behavior to its owning boundary.
- Run the directly importing tests below, then the architecture/import-linter checks when imports or public ownership change.

### Regeneration and review checklist

1. Modify [src/learnloop/notebook_authoring/scratch.py](../../../../../../src/learnloop/notebook_authoring/scratch.py) and its owning tests.
2. Regenerate [[Module Catalog]] so imports, symbols, source provenance, and test anchors remain current.
3. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_validate.py`.
4. If ownership or workflow behavior changed, update the linked canonical concept or workflow note—not a duplicate explanation here.
