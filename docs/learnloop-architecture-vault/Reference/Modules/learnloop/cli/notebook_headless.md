---
title: "learnloop.cli.notebook_headless"
type: "module-reference"
status: "current"
refactor_status: "ACTIVE"
version: "1.0.0"
source_path: "src/learnloop/cli/notebook_headless.py"
source_paths:
  - "src/learnloop/cli/notebook_headless.py"
generated: true
generated_at: "2026-11-02"
package: "learnloop.cli"
layer: "adapter"
concepts:
  - "Architecture Overview"
workflows:
  - "Initialize a Vault"
  - "Start a Learning Cycle"
  - "Import Canonical Sources"
  - "Inspect Persistent State"
aliases:
  - "learnloop.cli.notebook_headless module"
  - "src/learnloop/cli/notebook_headless.py"
tags:
  - "docs/module"
  - "architecture/reference"
  - "refactor/active"
  - "layer/adapter"
  - "package/learnloop-cli"
---

# `learnloop.cli.notebook_headless`

> [!info] Generated source reference
> Facts in this note are generated from the Python AST and repository tests, at the commit in [[Reference/_generated|Generated Reference Provenance]]. Purpose and change guidance are conservative inferences from those facts. Regenerate with `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_generate.py`; do not hand-edit generated sections.

Up: [[Reference/Modules/learnloop/cli/_package|learnloop.cli]] · Root: [[Module Catalog]] · Jump to [[#Public API|API]], [[#Who imports or calls it|callers]], [[#Tests that define behavior|tests]], or [[#Modification guidance|change guidance]].

## Why this module exists

`learnloop.cli.notebook_headless` exists within [[Reference/Modules/learnloop/cli/_package|learnloop.cli]] to own the behavior summarized by its module contract: A notebook run with no window: a session of the runtime, joined as a frame through its proxy, every message kept.

The authoritative system-level explanation remains in [[Architecture Overview]]; this note records where this source module participates rather than restating those concepts.

^module-purpose

## Source facts

| Fact | Value |
|---|---|
| Source | [src/learnloop/cli/notebook_headless.py](../../../../../../src/learnloop/cli/notebook_headless.py) |
| Source lines | 212 |
| Owning package | [[Reference/Modules/learnloop/cli/_package|learnloop.cli]] |
| Architecture layer | `adapter` |
| Refactor status | `ACTIVE` |

## Public API

- `class StateRun` ([source](../../../../../../src/learnloop/cli/notebook_headless.py), line 55)
- `run_headless(source: bytes, *, held: Sequence[str], limits: Limits, locked_passes: int, state_seconds: float=STATE_SECONDS, settle_seconds: float=SETTLE_SECONDS, make_runtime: Callable[[Path], Any] | None=None) -> list[StateRun]` ([source](../../../../../../src/learnloop/cli/notebook_headless.py), line 68) — Run ``source`` headlessly: ``locked_passes`` locked states in fresh sessions, and after the first, the ``released`` state when ``held`` names cells.

### Module constants

- `STATE_SECONDS` ([src/learnloop/cli/notebook_headless.py](../../../../../../src/learnloop/cli/notebook_headless.py), line 36)
- `SETTLE_SECONDS` ([src/learnloop/cli/notebook_headless.py](../../../../../../src/learnloop/cli/notebook_headless.py), line 40)
- `LOCKED` ([src/learnloop/cli/notebook_headless.py](../../../../../../src/learnloop/cli/notebook_headless.py), line 42)
- `RELEASED` ([src/learnloop/cli/notebook_headless.py](../../../../../../src/learnloop/cli/notebook_headless.py), line 43)
- `COMPLETED` ([src/learnloop/cli/notebook_headless.py](../../../../../../src/learnloop/cli/notebook_headless.py), line 44)
- `TIMED_OUT` ([src/learnloop/cli/notebook_headless.py](../../../../../../src/learnloop/cli/notebook_headless.py), line 45)
- `CRASHED` ([src/learnloop/cli/notebook_headless.py](../../../../../../src/learnloop/cli/notebook_headless.py), line 46)
- `FAILED_TO_START` ([src/learnloop/cli/notebook_headless.py](../../../../../../src/learnloop/cli/notebook_headless.py), line 47)
- `REFUSED` ([src/learnloop/cli/notebook_headless.py](../../../../../../src/learnloop/cli/notebook_headless.py), line 48)
- `VAULT_KEY` ([src/learnloop/cli/notebook_headless.py](../../../../../../src/learnloop/cli/notebook_headless.py), line 51)

## Internal implementation anchors

- `_one_session(runtime: Any, source: bytes, index: int, held: list[str], limits: Limits, state_seconds: float, settle_seconds: float) -> list[StateRun]` ([source](../../../../../../src/learnloop/cli/notebook_headless.py), line 92)
- `_wait_started(runtime: Any, session_id: str, timeout: float) -> dict[str, Any]` ([source](../../../../../../src/learnloop/cli/notebook_headless.py), line 112)
- `_session_facts(status: dict[str, Any]) -> dict[str, Any]` ([source](../../../../../../src/learnloop/cli/notebook_headless.py), line 121)
- `async _frame(runtime: Any, session_id: str, frame_url: str, index: int, held: list[str], state_seconds: float, settle_seconds: float) -> list[StateRun]` ([source](../../../../../../src/learnloop/cli/notebook_headless.py), line 125) — Join the session as a frame would (WebSocket, then ``instantiate``), record the locked state, then release the held cells through the runtime and record the released state.
- `async _observe(ws: Any, messages: list[tuple[float, str]], began: float, state_seconds: float, settle_seconds: float) -> tuple[str, str | None]` ([source](../../../../../../src/learnloop/cli/notebook_headless.py), line 178) — Keep every message until the state settles (a finished run, no cell queued or running, then a quiet socket), the budget passes, or the socket closes.

## Who imports or calls it

> [!note] Static evidence boundary
> “Calls” below means a direct call through a statically imported name that the AST can resolve. Registry, entry-point, reflection, and string-based dispatch can add runtime consumers.

- [[Reference/Modules/learnloop/cli/notebook|learnloop.cli.notebook]] — imports `STATE_SECONDS`, `run_headless`; statically calls `run_headless`

## Dependencies

### LearnLoop dependencies

- [[Reference/Modules/learnloop/notebook_runtime/adapter|learnloop.notebook_runtime.adapter]] — imports `module`; calls `cell_progress`, `is_completed_run`
- [[Reference/Modules/learnloop/notebook_runtime/hostfiles|learnloop.notebook_runtime.hostfiles]] — imports `module`; calls `private_dir`
- [[Reference/Modules/learnloop/notebook_runtime/runtime|learnloop.notebook_runtime.runtime]] — imports `NotebookRuntime`; calls `NotebookRuntime`
- [[Reference/Modules/learnloop/notebook_runtime/sandbox|learnloop.notebook_runtime.sandbox]] — imports `Limits`, `runtime_base_dir`; calls `runtime_base_dir`
- [[Reference/Modules/learnloop/notebook_runtime/settings|learnloop.notebook_runtime.settings]] — imports `module`

### Platform and third-party dependencies

- Standard library: `__future__`, `asyncio`, `collections`, `dataclasses`, `pathlib`, `secrets`, `shutil`, `time`, `typing`, `urllib`
- Third party: `httpx`, `websockets`

## Larger workflow participation

Use this module in context through:

- [[Initialize a Vault]]
- [[Start a Learning Cycle]]
- [[Import Canonical Sources]]
- [[Inspect Persistent State]]

Static participation evidence comes from [[Reference/Modules/learnloop/cli/notebook|learnloop.cli.notebook]].

The workflow notes own end-to-end sequencing; this reference owns only the module-level source map, contracts, and change surface.

## Tests that define behavior

- [tests/test_notebook_run_sandbox.py](../../../../../../tests/test_notebook_run_sandbox.py) — direct import
  - `test_a_widget_example_slice_from_the_installed_toolbox_executes`

## Modification guidance

- Change request/response adaptation or presentation here. Put reusable learning policy in its domain package, not in the adapter.
- Run the directly importing tests below, then the architecture/import-linter checks when imports or public ownership change.

### Regeneration and review checklist

1. Modify [src/learnloop/cli/notebook_headless.py](../../../../../../src/learnloop/cli/notebook_headless.py) and its owning tests.
2. Regenerate [[Module Catalog]] so imports, symbols, source provenance, and test anchors remain current.
3. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_validate.py`.
4. If ownership or workflow behavior changed, update the linked canonical concept or workflow note—not a duplicate explanation here.
