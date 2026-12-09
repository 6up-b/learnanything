---
title: "learnloop.notebook_authoring.run_check"
type: "module-reference"
status: "current"
refactor_status: "ACTIVE"
version: "1.0.0"
source_path: "src/learnloop/notebook_authoring/run_check.py"
source_paths:
  - "src/learnloop/notebook_authoring/run_check.py"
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
  - "learnloop.notebook_authoring.run_check module"
  - "src/learnloop/notebook_authoring/run_check.py"
tags:
  - "docs/module"
  - "architecture/reference"
  - "refactor/active"
  - "layer/domain"
  - "package/learnloop-notebook-authoring"
---

# `learnloop.notebook_authoring.run_check`

> [!info] Generated source reference
> Facts in this note are generated from the Python AST and repository tests, at the commit in [[Reference/_generated|Generated Reference Provenance]]. Purpose and change guidance are conservative inferences from those facts. Regenerate with `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_generate.py`; do not hand-edit generated sections.

Up: [[Reference/Modules/learnloop/notebook_authoring/_package|learnloop.notebook_authoring]] · Root: [[Module Catalog]] · Jump to [[#Public API|API]], [[#Who imports or calls it|callers]], [[#Tests that define behavior|tests]], or [[#Modification guidance|change guidance]].

## Why this module exists

`learnloop.notebook_authoring.run_check` exists within [[Reference/Modules/learnloop/notebook_authoring/_package|learnloop.notebook_authoring]] to own the behavior summarized by its module contract: Run one notebook revision in the sandbox and report what ran: ``learnloop notebook check PATH --scope run``.

The authoritative system-level explanation remains in [[Architecture Overview]]; this note records where this source module participates rather than restating those concepts.

^module-purpose

## Source facts

| Fact | Value |
|---|---|
| Source | [src/learnloop/notebook_authoring/run_check.py](../../../../../../src/learnloop/notebook_authoring/run_check.py) |
| Source lines | 102 |
| Owning package | [[Reference/Modules/learnloop/notebook_authoring/_package|learnloop.notebook_authoring]] |
| Architecture layer | `domain` |
| Refactor status | `ACTIVE` |

## Public API

- `record_run(source: bytes, *, run: Runner, limits: dict[str, Any], state_seconds: float) -> dict[str, Any]` ([source](../../../../../../src/learnloop/notebook_authoring/run_check.py), line 28) — The record and findings of one revision: parsed with the pinned parser (never imported), run through ``run``, checked by every entry of ``RUN_CHECKS``.
- `run_and_record(source: bytes, *, run: Runner, limits: dict[str, Any], state_seconds: float) -> tuple[dict[str, Any], Sequence[dict[str, Any]]]` ([source](../../../../../../src/learnloop/notebook_authoring/run_check.py), line 35) — :func:`record_run`'s result and the states ``run`` returned (a layout run reads their page measurements).
- `summarize(result: dict[str, Any]) -> str` ([source](../../../../../../src/learnloop/notebook_authoring/run_check.py), line 50)
- `check_run(path: Path, out: Path, *, run: Runner, limits: dict[str, Any], state_seconds: float) -> tuple[dict[str, Any], str]` ([source](../../../../../../src/learnloop/notebook_authoring/run_check.py), line 63)
- `example_source(row: dict[str, Any]) -> str` ([source](../../../../../../src/learnloop/notebook_authoring/run_check.py), line 82) — An example slice (an :mod:`examples` candidate: the focal cell and its ancestors) as a notebook of its own.
- `execute_example(row: dict[str, Any], *, run: Runner, limits: dict[str, Any], state_seconds: float) -> dict[str, Any]` ([source](../../../../../../src/learnloop/notebook_authoring/run_check.py), line 89) — Run one example slice in the sandbox: its candidate row with ``execution`` set from the run (``passed`` only when the run has no finding) and the record's digest; ``render`` stays pending until a layout run.

### Module constants

- `REPORT_FILES` ([src/learnloop/notebook_authoring/run_check.py](../../../../../../src/learnloop/notebook_authoring/run_check.py), line 25)

## Internal implementation anchors

No private top-level function or class definition is declared in this file.

## Who imports or calls it

> [!note] Static evidence boundary
> “Calls” below means a direct call through a statically imported name that the AST can resolve. Registry, entry-point, reflection, and string-based dispatch can add runtime consumers.

- [[Reference/Modules/learnloop/cli/notebook|learnloop.cli.notebook]] — imports `check_run`; statically calls `check_run`
- [[Reference/Modules/learnloop/notebook_authoring/layout_check|learnloop.notebook_authoring.layout_check]] — imports `Runner`, `run_and_record`; statically calls `run_and_record`

## Dependencies

### LearnLoop dependencies

- [[Reference/Modules/learnloop/notebook_authoring/check|learnloop.notebook_authoring.check]] — imports `_output_directory`, `write_reports`; calls `_output_directory`, `write_reports`
- [[Reference/Modules/learnloop/notebook_authoring/contract_check|learnloop.notebook_authoring.contract_check]] — imports `_read`; calls `_read`
- [[Reference/Modules/learnloop/notebook_authoring/dependencies|learnloop.notebook_authoring.dependencies]] — imports `notebook_pins`; calls `notebook_pins`
- [[Reference/Modules/learnloop/notebook_authoring/marimo_adapter|learnloop.notebook_authoring.marimo_adapter]] — imports `generate`, `inspect_cells`; calls `generate`, `inspect_cells`
- [[Reference/Modules/learnloop/notebook_authoring/run_record|learnloop.notebook_authoring.run_record]] — imports `LOCKED_PASSES`, `build_record`, `run_findings`, `volatile_patterns`; calls `build_record`, `run_findings`, `volatile_patterns`
- [[Reference/Modules/learnloop/notebook_authoring/scratch|learnloop.notebook_authoring.scratch]] — imports `directory_fd`; calls `directory_fd`
- [[Reference/Modules/learnloop/notebook_authoring/tool_notes|learnloop.notebook_authoring.tool_notes]] — imports `TOOL_NOTES`

### Platform and third-party dependencies

- Standard library: `__future__`, `collections`, `hashlib`, `pathlib`, `typing`
- Third party: none imported directly

## Larger workflow participation

Use this module in context through:

- [[Initialize a Vault]]
- [[Start a Learning Cycle]]

Static participation evidence comes from [[Reference/Modules/learnloop/cli/notebook|learnloop.cli.notebook]], [[Reference/Modules/learnloop/notebook_authoring/layout_check|learnloop.notebook_authoring.layout_check]].

The workflow notes own end-to-end sequencing; this reference owns only the module-level source map, contracts, and change surface.

## Tests that define behavior

- [tests/test_notebook_run.py](../../../../../../tests/test_notebook_run.py) — direct import
  - `test_an_example_slice_is_executed_as_a_notebook_of_its_own`
  - `test_the_run_check_writes_its_report_and_refuses_an_output_before_running`
- [tests/test_notebook_run_sandbox.py](../../../../../../tests/test_notebook_run_sandbox.py) — direct import
  - `test_a_widget_example_slice_from_the_installed_toolbox_executes`

## Modification guidance

- Make changes here when the responsibility remains run check within learnloop.notebook_authoring; otherwise move the behavior to its owning boundary.
- Run the directly importing tests below, then the architecture/import-linter checks when imports or public ownership change.

### Regeneration and review checklist

1. Modify [src/learnloop/notebook_authoring/run_check.py](../../../../../../src/learnloop/notebook_authoring/run_check.py) and its owning tests.
2. Regenerate [[Module Catalog]] so imports, symbols, source provenance, and test anchors remain current.
3. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_validate.py`.
4. If ownership or workflow behavior changed, update the linked canonical concept or workflow note—not a duplicate explanation here.
