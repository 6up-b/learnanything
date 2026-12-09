---
title: "learnloop.notebook_authoring.run_record"
type: "module-reference"
status: "current"
refactor_status: "ACTIVE"
version: "1.0.0"
source_path: "src/learnloop/notebook_authoring/run_record.py"
source_paths:
  - "src/learnloop/notebook_authoring/run_record.py"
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
  - "learnloop.notebook_authoring.run_record module"
  - "src/learnloop/notebook_authoring/run_record.py"
tags:
  - "docs/module"
  - "architecture/reference"
  - "refactor/active"
  - "layer/domain"
  - "package/learnloop-notebook-authoring"
---

# `learnloop.notebook_authoring.run_record`

> [!info] Generated source reference
> Facts in this note are generated from the Python AST and repository tests, at the commit in [[Reference/_generated|Generated Reference Provenance]]. Purpose and change guidance are conservative inferences from those facts. Regenerate with `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_generate.py`; do not hand-edit generated sections.

Up: [[Reference/Modules/learnloop/notebook_authoring/_package|learnloop.notebook_authoring]] · Root: [[Module Catalog]] · Jump to [[#Public API|API]], [[#Who imports or calls it|callers]], [[#Tests that define behavior|tests]], or [[#Modification guidance|change guidance]].

## Why this module exists

`learnloop.notebook_authoring.run_record` exists within [[Reference/Modules/learnloop/notebook_authoring/_package|learnloop.notebook_authoring]] to own the behavior summarized by its module contract: A recorded sandboxed run of one notebook revision, and the checks that read it.

The authoritative system-level explanation remains in [[Architecture Overview]]; this note records where this source module participates rather than restating those concepts.

^module-purpose

## Source facts

| Fact | Value |
|---|---|
| Source | [src/learnloop/notebook_authoring/run_record.py](../../../../../../src/learnloop/notebook_authoring/run_record.py) |
| Source lines | 373 |
| Owning package | [[Reference/Modules/learnloop/notebook_authoring/_package|learnloop.notebook_authoring]] |
| Architecture layer | `domain` |
| Refactor status | `ACTIVE` |

## Public API

- `reduce_state(messages: Iterable[tuple[float, str]], *, volatile: Sequence[re.Pattern[str]]=()) -> dict[str, Any]` ([source](../../../../../../src/learnloop/notebook_authoring/run_record.py), line 73) — One state's messages to per-cell observations keyed by marimo's cell id, with the cells marimo reported.
- `build_record(states: Sequence[dict[str, Any]], *, artifact: bytes, structure: list[dict[str, Any]], pins: dict[str, str], limits: dict[str, Any], state_seconds: float, volatile: Sequence[re.Pattern[str]]=()) -> dict[str, Any]` ([source](../../../../../../src/learnloop/notebook_authoring/run_record.py), line 158) — The record of a run: ``states`` as the headless runner returns them (as mappings), joined with the artifact's parsed cells (``structure``: the static parser's cells, in file order) so each receipt names its cell and says whether it was due to run in that state.
- `check_outcomes(record: dict[str, Any], context: dict[str, Any]) -> list[Finding]` ([source](../../../../../../src/learnloop/notebook_authoring/run_record.py), line 225) — Every recorded state finished: none timed out, crashed, failed to start or was refused.
- `check_errors(record: dict[str, Any], context: dict[str, Any]) -> list[Finding]` ([source](../../../../../../src/learnloop/notebook_authoring/run_record.py), line 232) — No cell's last run ended in an error (``mo.stop`` is not one), in any state: held cells included.
- `check_due_cells_ran(record: dict[str, Any], context: dict[str, Any]) -> list[Finding]` ([source](../../../../../../src/learnloop/notebook_authoring/run_record.py), line 241) — Every cell due in a state ran there (not held, not downstream of a held cell; in the released state, the released cells and their dependents), or, for a Markdown-only cell, was rendered by the kernel without a run.
- `check_cells_finished(record: dict[str, Any], context: dict[str, Any]) -> list[Finding]` ([source](../../../../../../src/learnloop/notebook_authoring/run_record.py), line 253) — Every cell that started a run finished it.
- `check_coverage(record: dict[str, Any], context: dict[str, Any]) -> list[Finding]` ([source](../../../../../../src/learnloop/notebook_authoring/run_record.py), line 261) — The record covers what the revision owes: ``LOCKED_PASSES`` locked states, a released state when any cell is held, and in each state a receipt for every cell marimo reported under the names the parser reads.
- `check_reproducible(record: dict[str, Any], context: dict[str, Any]) -> list[Finding]` ([source](../../../../../../src/learnloop/notebook_authoring/run_record.py), line 284) — Each cell's output is the same in every locked pass (marimo's own per-run identifiers, and any pattern a tool's entry declares ``volatile``, are taken out first).
- `check_bound(record: dict[str, Any], context: dict[str, Any]) -> list[Finding]` ([source](../../../../../../src/learnloop/notebook_authoring/run_record.py), line 302) — The record is of this artifact's bytes on the pins installed now; anything else is a stale run.
- `run_findings(record: dict[str, Any], *, artifact: bytes, pins: dict[str, str]) -> list[Finding]` ([source](../../../../../../src/learnloop/notebook_authoring/run_record.py), line 327)
- `volatile_patterns(tool_notes: dict[str, dict[str, Any]]) -> list[re.Pattern[str]]` ([source](../../../../../../src/learnloop/notebook_authoring/run_record.py), line 335) — The ``volatile`` patterns tool entries declare: per-run identifiers a tool writes into its output.
- `marimo_message_problems() -> list[str]` ([source](../../../../../../src/learnloop/notebook_authoring/run_record.py), line 341) — Every marimo message fact above that the installed marimo no longer has; empty when all hold.

### Module constants

- `SCHEMA` ([src/learnloop/notebook_authoring/run_record.py](../../../../../../src/learnloop/notebook_authoring/run_record.py), line 21)
- `LOCKED_PASSES` ([src/learnloop/notebook_authoring/run_record.py](../../../../../../src/learnloop/notebook_authoring/run_record.py), line 25)
- `KERNEL_READY_OP` ([src/learnloop/notebook_authoring/run_record.py](../../../../../../src/learnloop/notebook_authoring/run_record.py), line 28)
- `CELL_OP` ([src/learnloop/notebook_authoring/run_record.py](../../../../../../src/learnloop/notebook_authoring/run_record.py), line 29)
- `COMPLETED_RUN_OP` ([src/learnloop/notebook_authoring/run_record.py](../../../../../../src/learnloop/notebook_authoring/run_record.py), line 30)
- `MODEL_LIFECYCLE_OP` ([src/learnloop/notebook_authoring/run_record.py](../../../../../../src/learnloop/notebook_authoring/run_record.py), line 31)
- `BANNER_OP` ([src/learnloop/notebook_authoring/run_record.py](../../../../../../src/learnloop/notebook_authoring/run_record.py), line 33)
- `ERROR_MIMETYPE` ([src/learnloop/notebook_authoring/run_record.py](../../../../../../src/learnloop/notebook_authoring/run_record.py), line 34)
- `STOPPED_ERROR` ([src/learnloop/notebook_authoring/run_record.py](../../../../../../src/learnloop/notebook_authoring/run_record.py), line 36)
- `BUSY_STATUSES` ([src/learnloop/notebook_authoring/run_record.py](../../../../../../src/learnloop/notebook_authoring/run_record.py), line 37)
- `_RANDOM_ID` ([src/learnloop/notebook_authoring/run_record.py](../../../../../../src/learnloop/notebook_authoring/run_record.py), line 39)
- `ERROR_MESSAGE_CHARS` ([src/learnloop/notebook_authoring/run_record.py](../../../../../../src/learnloop/notebook_authoring/run_record.py), line 41)
- `RUN_CHECKS` ([src/learnloop/notebook_authoring/run_record.py](../../../../../../src/learnloop/notebook_authoring/run_record.py), line 316)

## Internal implementation anchors

- `_load(message: str) -> tuple[str | None, dict[str, Any]]` ([source](../../../../../../src/learnloop/notebook_authoring/run_record.py), line 44)
- `_normalized(data: Any, model_ids: dict[str, str], volatile: Sequence[re.Pattern[str]]) -> str` ([source](../../../../../../src/learnloop/notebook_authoring/run_record.py), line 55)
- `_errors(output: dict[str, Any]) -> list[dict[str, Any]]` ([source](../../../../../../src/learnloop/notebook_authoring/run_record.py), line 65)
- `_descendants(structure: list[dict[str, Any]], roots: set[str]) -> set[str]` ([source](../../../../../../src/learnloop/notebook_authoring/run_record.py), line 141) — Cell ids (the parser's) downstream of ``roots`` in marimo's dataflow graph, roots excluded.
- `_finding(kind: str, message: str, *, cells: Sequence[str]=(), state: str | None=None, **extra: Any) -> Finding` ([source](../../../../../../src/learnloop/notebook_authoring/run_record.py), line 216)
- `_label(state: dict[str, Any]) -> str` ([source](../../../../../../src/learnloop/notebook_authoring/run_record.py), line 221)

## Who imports or calls it

> [!note] Static evidence boundary
> “Calls” below means a direct call through a statically imported name that the AST can resolve. Registry, entry-point, reflection, and string-based dispatch can add runtime consumers.

- [[Reference/Modules/learnloop/notebook_authoring/layout_record|learnloop.notebook_authoring.layout_record]] — imports `COMPLETED`, `Finding`, `_finding`; statically calls `_finding`
- [[Reference/Modules/learnloop/notebook_authoring/run_check|learnloop.notebook_authoring.run_check]] — imports `LOCKED_PASSES`, `build_record`, `run_findings`, `volatile_patterns`; statically calls `build_record`, `run_findings`, `volatile_patterns`

## Dependencies

### LearnLoop dependencies

No internal Python dependency was found by static analysis.

### Platform and third-party dependencies

- Standard library: `__future__`, `collections`, `hashlib`, `importlib`, `json`, `re`, `typing`
- Third party: none imported directly

## Larger workflow participation

Use this module in context through:

- [[Initialize a Vault]]
- [[Start a Learning Cycle]]

Static participation evidence comes from [[Reference/Modules/learnloop/notebook_authoring/layout_record|learnloop.notebook_authoring.layout_record]], [[Reference/Modules/learnloop/notebook_authoring/run_check|learnloop.notebook_authoring.run_check]].

The workflow notes own end-to-end sequencing; this reference owns only the module-level source map, contracts, and change surface.

## Tests that define behavior

- [tests/test_notebook_run.py](../../../../../../tests/test_notebook_run.py) — direct import
  - `test_a_second_run_replaces_the_first_runs_error`
  - `test_a_tools_volatile_pattern_is_one_entry_and_taken_out_before_comparing`
  - `test_an_error_is_kept_without_its_traceback_and_mo_stop_is_not_one`
  - `test_each_break_fails_its_check`
  - `test_every_check_has_a_deliberate_break`
  - `test_marimos_per_run_identifiers_do_not_count_as_a_changed_output`
  - `test_the_installed_marimo_still_sends_the_messages_the_record_reads`
  - `test_the_record_names_the_pins_and_a_pin_change_is_a_stale_run`

## Modification guidance

- Make changes here when the responsibility remains run record within learnloop.notebook_authoring; otherwise move the behavior to its owning boundary.
- Run the directly importing tests below, then the architecture/import-linter checks when imports or public ownership change.

### Regeneration and review checklist

1. Modify [src/learnloop/notebook_authoring/run_record.py](../../../../../../src/learnloop/notebook_authoring/run_record.py) and its owning tests.
2. Regenerate [[Module Catalog]] so imports, symbols, source provenance, and test anchors remain current.
3. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_validate.py`.
4. If ownership or workflow behavior changed, update the linked canonical concept or workflow note—not a duplicate explanation here.
