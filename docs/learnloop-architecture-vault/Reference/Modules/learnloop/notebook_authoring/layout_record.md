---
title: "learnloop.notebook_authoring.layout_record"
type: "module-reference"
status: "current"
refactor_status: "ACTIVE"
version: "1.0.0"
source_path: "src/learnloop/notebook_authoring/layout_record.py"
source_paths:
  - "src/learnloop/notebook_authoring/layout_record.py"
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
  - "learnloop.notebook_authoring.layout_record module"
  - "src/learnloop/notebook_authoring/layout_record.py"
tags:
  - "docs/module"
  - "architecture/reference"
  - "refactor/active"
  - "layer/domain"
  - "package/learnloop-notebook-authoring"
---

# `learnloop.notebook_authoring.layout_record`

> [!info] Generated source reference
> Facts in this note are generated from the Python AST and repository tests, at the commit in [[Reference/_generated|Generated Reference Provenance]]. Purpose and change guidance are conservative inferences from those facts. Regenerate with `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_generate.py`; do not hand-edit generated sections.

Up: [[Reference/Modules/learnloop/notebook_authoring/_package|learnloop.notebook_authoring]] · Root: [[Module Catalog]] · Jump to [[#Public API|API]], [[#Who imports or calls it|callers]], [[#Tests that define behavior|tests]], or [[#Modification guidance|change guidance]].

## Why this module exists

`learnloop.notebook_authoring.layout_record` exists within [[Reference/Modules/learnloop/notebook_authoring/_package|learnloop.notebook_authoring]] to own the behavior summarized by its module contract: A layout run's record and the checks that read it (spec §11.5 layer 1: the layout lint).

The authoritative system-level explanation remains in [[Architecture Overview]]; this note records where this source module participates rather than restating those concepts.

^module-purpose

## Source facts

| Fact | Value |
|---|---|
| Source | [src/learnloop/notebook_authoring/layout_record.py](../../../../../../src/learnloop/notebook_authoring/layout_record.py) |
| Source lines | 311 |
| Owning package | [[Reference/Modules/learnloop/notebook_authoring/_package|learnloop.notebook_authoring]] |
| Architecture layer | `domain` |
| Refactor status | `ACTIVE` |

## Public API

- `probe_args() -> dict[str, Any]` ([source](../../../../../../src/learnloop/notebook_authoring/layout_record.py), line 64) — What the browser driver passes the probe with every ``op``.
- `probe_sha256() -> str` ([source](../../../../../../src/learnloop/notebook_authoring/layout_record.py), line 72)
- `build_layout(states: Sequence[dict[str, Any]], run_record: dict[str, Any]) -> dict[str, Any]` ([source](../../../../../../src/learnloop/notebook_authoring/layout_record.py), line 76) — The layout record: each recorded state's ``observed`` page measurement, keyed by the run record's state labels and cell names.
- `check_measured(record: dict[str, Any], context: dict[str, Any]) -> list[Finding]` ([source](../../../../../../src/learnloop/notebook_authoring/layout_record.py), line 130) — Every state that completed was measured, cell for cell, on a quiet page: the page showed the revision's cells, in its order, found each one, and was settled (no request in flight, fonts loaded, finite animations done) before each cell was measured.
- `check_palette(record: dict[str, Any], context: dict[str, Any]) -> list[Finding]` ([source](../../../../../../src/learnloop/notebook_authoring/layout_record.py), line 204) — Every opaque background in a cell's output is one of the page's own colours (its root's custom properties and its page background), compared as the engine paints them (8-bit sRGB).
- `placements(record: dict[str, Any]) -> list[dict[str, Any]]` ([source](../../../../../../src/learnloop/notebook_authoring/layout_record.py), line 222) — Every measured non-empty cell's placement numbers, for the record and the owner's choice of the two values.
- `check_placement(record: dict[str, Any], context: dict[str, Any]) -> list[Finding]` ([source](../../../../../../src/learnloop/notebook_authoring/layout_record.py), line 237) — Outputs are not much narrower than their cell, nor off-center, by the owner's two values; with a value unset this checks nothing (the numbers are in the record's advisories).
- `check_bound(record: dict[str, Any], context: dict[str, Any]) -> list[Finding]` ([source](../../../../../../src/learnloop/notebook_authoring/layout_record.py), line 256) — The layout record is of this artifact, on these pins, measured by this probe.
- `layout_findings(record: dict[str, Any], *, artifact: bytes, pins: dict[str, str]) -> list[Finding]` ([source](../../../../../../src/learnloop/notebook_authoring/layout_record.py), line 287)
- `excepted(record: dict[str, Any]) -> list[dict[str, Any]]` ([source](../../../../../../src/learnloop/notebook_authoring/layout_record.py), line 295) — The candidates a registered exception covered, so a reader can see what was not counted and why.

### Module constants

- `SCHEMA` ([src/learnloop/notebook_authoring/layout_record.py](../../../../../../src/learnloop/notebook_authoring/layout_record.py), line 27)
- `MEASURED_PASSES` ([src/learnloop/notebook_authoring/layout_record.py](../../../../../../src/learnloop/notebook_authoring/layout_record.py), line 31)
- `RENDER_TOLERANCE_PX` ([src/learnloop/notebook_authoring/layout_record.py](../../../../../../src/learnloop/notebook_authoring/layout_record.py), line 36)
- `PRESENTATION_SETTINGS` ([src/learnloop/notebook_authoring/layout_record.py](../../../../../../src/learnloop/notebook_authoring/layout_record.py), line 41)
- `LAYOUT_EXCEPTIONS` ([src/learnloop/notebook_authoring/layout_record.py](../../../../../../src/learnloop/notebook_authoring/layout_record.py), line 50)
- `LAYOUT_CHECKS` ([src/learnloop/notebook_authoring/layout_record.py](../../../../../../src/learnloop/notebook_authoring/layout_record.py), line 274)

## Internal implementation anchors

- `_label(state: dict[str, Any]) -> str` ([source](../../../../../../src/learnloop/notebook_authoring/layout_record.py), line 111)
- `_measured(record: dict[str, Any]) -> list[dict[str, Any]]` ([source](../../../../../../src/learnloop/notebook_authoring/layout_record.py), line 115)
- `_kept(candidates: Sequence[dict[str, Any]], check: str) -> list[dict[str, Any]]` ([source](../../../../../../src/learnloop/notebook_authoring/layout_record.py), line 119) — The candidates no registered exception for ``check`` covers.
- `_past(candidate: dict[str, Any]) -> bool` ([source](../../../../../../src/learnloop/notebook_authoring/layout_record.py), line 126)
- `_per_candidate(kind: str, list_name: str, check: str, message: Callable[[dict[str, Any], dict[str, Any]], str]) -> Callable[[dict[str, Any], dict[str, Any]], list[Finding]]` ([source](../../../../../../src/learnloop/notebook_authoring/layout_record.py), line 158)

## Who imports or calls it

> [!note] Static evidence boundary
> “Calls” below means a direct call through a statically imported name that the AST can resolve. Registry, entry-point, reflection, and string-based dispatch can add runtime consumers.

- [[Reference/Modules/learnloop/cli/notebook|learnloop.cli.notebook]] — imports `MEASURED_PASSES`, `probe_args`; statically calls `probe_args`
- [[Reference/Modules/learnloop/notebook_authoring/layout_check|learnloop.notebook_authoring.layout_check]] — imports `PRESENTATION_SETTINGS`, `build_layout`, `excepted`, `layout_findings`, `placements`; statically calls `build_layout`, `excepted`, `layout_findings`, `placements`

## Dependencies

### LearnLoop dependencies

- [[Reference/Modules/learnloop/notebook_authoring/layout_probe|learnloop.notebook_authoring.layout_probe]] — imports `module`
- [[Reference/Modules/learnloop/notebook_authoring/run_record|learnloop.notebook_authoring.run_record]] — imports `COMPLETED`, `Finding`, `_finding`; calls `_finding`

### Platform and third-party dependencies

- Standard library: `__future__`, `collections`, `hashlib`, `typing`
- Third party: none imported directly

## Larger workflow participation

Use this module in context through:

- [[Initialize a Vault]]
- [[Start a Learning Cycle]]

Static participation evidence comes from [[Reference/Modules/learnloop/cli/notebook|learnloop.cli.notebook]], [[Reference/Modules/learnloop/notebook_authoring/layout_check|learnloop.notebook_authoring.layout_check]].

The workflow notes own end-to-end sequencing; this reference owns only the module-level source map, contracts, and change surface.

## Tests that define behavior

- [tests/test_notebook_layout.py](../../../../../../tests/test_notebook_layout.py) — direct import
  - `test_a_cell_or_state_measured_on_a_page_that_was_not_quiet_is_a_layout_gap`
  - `test_a_function_cells_mark_on_the_page_is_its_name_and_findings_carry_the_cells_position`
  - `test_a_measurement_that_ran_out_of_time_is_a_layout_gap`
  - `test_a_registered_exception_covers_only_its_own_checks_and_is_kept_in_view`
  - `test_a_state_that_did_not_complete_is_the_run_checks_not_a_layout_gap`
  - `test_candidates_the_page_set_aside_for_an_exception_are_reported_as_excepted`
  - `test_candidates_within_the_rendering_tolerance_are_not_findings`
  - `test_each_break_fails_its_check`
  - `test_every_check_has_a_deliberate_break_and_a_broken_cell`
  - `test_exceptions_are_declarative_entries_with_selectors_checks_and_reasons`
  - `test_only_the_first_sessions_states_are_measured_and_a_page_with_other_cells_is_a_gap`
  - `test_the_owners_presentation_values_are_unset_and_placement_fails_nothing_while_unset`
- [tests/test_notebook_layout_browser.py](../../../../../../tests/test_notebook_layout_browser.py) — direct import
  - `test_a_measurement_that_never_returns_is_an_error_within_the_hosts_deadline`
  - `test_a_page_that_never_settles_is_measured_as_unsettled_within_its_budget`
  - `test_a_real_finding_behind_more_covered_candidates_than_the_cap_is_still_found`
  - `test_a_registered_exception_holds_in_the_page`
  - `test_cells_with_the_same_name_are_measured_each_in_its_place`
  - `test_clean_cells_pass_every_check`
  - `test_each_broken_cell_is_caught_by_its_check`
- [tests/test_notebook_layout_sandbox.py](../../../../../../tests/test_notebook_layout_sandbox.py) — direct import
  - `test_placement_is_measured_and_judged_only_under_the_owners_values`

## Modification guidance

- Make changes here when the responsibility remains layout record within learnloop.notebook_authoring; otherwise move the behavior to its owning boundary.
- Run the directly importing tests below, then the architecture/import-linter checks when imports or public ownership change.

### Regeneration and review checklist

1. Modify [src/learnloop/notebook_authoring/layout_record.py](../../../../../../src/learnloop/notebook_authoring/layout_record.py) and its owning tests.
2. Regenerate [[Module Catalog]] so imports, symbols, source provenance, and test anchors remain current.
3. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_validate.py`.
4. If ownership or workflow behavior changed, update the linked canonical concept or workflow note—not a duplicate explanation here.
