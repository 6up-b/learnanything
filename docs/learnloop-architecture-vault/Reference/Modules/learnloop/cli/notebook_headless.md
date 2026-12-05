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
| Source lines | 277 |
| Owning package | [[Reference/Modules/learnloop/cli/_package|learnloop.cli]] |
| Architecture layer | `adapter` |
| Refactor status | `ACTIVE` |

## Public API

- `class StateRun` ([source](../../../../../../src/learnloop/cli/notebook_headless.py), line 61)
- `class FrameClosed(Exception)` ([source](../../../../../../src/learnloop/cli/notebook_headless.py), line 77) — The notebook server closed the frame's connection.
  - `__init__(self, code: int | None) -> None` (line 80; internal)
- `class Frame(Protocol)` ([source](../../../../../../src/learnloop/cli/notebook_headless.py), line 85) — One session's page, joined through its proxy as the session's only frame.
  - `async instantiate(self) -> str | None` (line 88; public) — Start the notebook as a frame does; None when marimo accepted it, otherwise why not.
  - `async recv(self) -> str` (line 91; public) — The next WebSocket message marimo sent the frame.
  - `async observe(self, state: str, pass_index: int) -> Any` (line 94; public) — What the frame records of a settled state beyond its messages (None for a frame without a page).
- `run_headless(source: bytes, *, held: Sequence[str], limits: Limits, locked_passes: int, state_seconds: float=STATE_SECONDS, settle_seconds: float=SETTLE_SECONDS, make_runtime: Callable[[Path], Any] | None=None, open_frame: FrameOpener | None=None) -> list[StateRun]` ([source](../../../../../../src/learnloop/cli/notebook_headless.py), line 102) — Run ``source`` headlessly: ``locked_passes`` locked states in fresh sessions, and after the first, the ``released`` state when ``held`` names cells.
- `async socket_frame(frame_url: str) -> AsyncIterator[Frame]` ([source](../../../../../../src/learnloop/cli/notebook_headless.py), line 185) — The frame with no page: marimo's WebSocket and the ``instantiate`` its page would send.

### Module constants

- `STATE_SECONDS` ([src/learnloop/cli/notebook_headless.py](../../../../../../src/learnloop/cli/notebook_headless.py), line 42)
- `SETTLE_SECONDS` ([src/learnloop/cli/notebook_headless.py](../../../../../../src/learnloop/cli/notebook_headless.py), line 46)
- `LOCKED` ([src/learnloop/cli/notebook_headless.py](../../../../../../src/learnloop/cli/notebook_headless.py), line 48)
- `RELEASED` ([src/learnloop/cli/notebook_headless.py](../../../../../../src/learnloop/cli/notebook_headless.py), line 49)
- `COMPLETED` ([src/learnloop/cli/notebook_headless.py](../../../../../../src/learnloop/cli/notebook_headless.py), line 50)
- `TIMED_OUT` ([src/learnloop/cli/notebook_headless.py](../../../../../../src/learnloop/cli/notebook_headless.py), line 51)
- `CRASHED` ([src/learnloop/cli/notebook_headless.py](../../../../../../src/learnloop/cli/notebook_headless.py), line 52)
- `FAILED_TO_START` ([src/learnloop/cli/notebook_headless.py](../../../../../../src/learnloop/cli/notebook_headless.py), line 53)
- `REFUSED` ([src/learnloop/cli/notebook_headless.py](../../../../../../src/learnloop/cli/notebook_headless.py), line 54)
- `VAULT_KEY` ([src/learnloop/cli/notebook_headless.py](../../../../../../src/learnloop/cli/notebook_headless.py), line 57)

## Internal implementation anchors

- `_one_session(runtime: Any, source: bytes, index: int, held: list[str], limits: Limits, state_seconds: float, settle_seconds: float, open_frame: FrameOpener) -> list[StateRun]` ([source](../../../../../../src/learnloop/cli/notebook_headless.py), line 128)
- `_wait_started(runtime: Any, session_id: str, timeout: float) -> dict[str, Any]` ([source](../../../../../../src/learnloop/cli/notebook_headless.py), line 148)
- `_session_facts(status: dict[str, Any]) -> dict[str, Any]` ([source](../../../../../../src/learnloop/cli/notebook_headless.py), line 157)
- `class _SocketFrame` ([source](../../../../../../src/learnloop/cli/notebook_headless.py), line 161)
- `async _frame(runtime: Any, session_id: str, frame_url: str, index: int, held: list[str], state_seconds: float, settle_seconds: float, open_frame: FrameOpener) -> list[StateRun]` ([source](../../../../../../src/learnloop/cli/notebook_headless.py), line 200) — Join the session as its frame (``open_frame``, then ``instantiate``), record the locked state, then release the held cells through the runtime and record the released state.
- `async _observe(frame: Frame, messages: list[tuple[float, str]], began: float, state_seconds: float, settle_seconds: float) -> tuple[str, str | None]` ([source](../../../../../../src/learnloop/cli/notebook_headless.py), line 248) — Keep every message until the state settles (a finished run, no cell queued or running, then a quiet socket), the budget passes, or the socket closes.

## Who imports or calls it

> [!note] Static evidence boundary
> “Calls” below means a direct call through a statically imported name that the AST can resolve. Registry, entry-point, reflection, and string-based dispatch can add runtime consumers.

- [[Reference/Modules/learnloop/cli/notebook|learnloop.cli.notebook]] — imports `STATE_SECONDS`, `run_headless`; statically calls `run_headless`
- [[Reference/Modules/learnloop/cli/notebook_browser|learnloop.cli.notebook_browser]] — imports `FrameClosed`, `FrameOpener`, `SETTLE_SECONDS`, `STATE_SECONDS`; statically calls `FrameClosed`

## Dependencies

### LearnLoop dependencies

- [[Reference/Modules/learnloop/notebook_runtime/adapter|learnloop.notebook_runtime.adapter]] — imports `module`; calls `cell_progress`, `is_completed_run`
- [[Reference/Modules/learnloop/notebook_runtime/hostfiles|learnloop.notebook_runtime.hostfiles]] — imports `module`; calls `private_dir`
- [[Reference/Modules/learnloop/notebook_runtime/runtime|learnloop.notebook_runtime.runtime]] — imports `NotebookRuntime`; calls `NotebookRuntime`
- [[Reference/Modules/learnloop/notebook_runtime/sandbox|learnloop.notebook_runtime.sandbox]] — imports `Limits`, `runtime_base_dir`; calls `runtime_base_dir`
- [[Reference/Modules/learnloop/notebook_runtime/settings|learnloop.notebook_runtime.settings]] — imports `module`

### Platform and third-party dependencies

- Standard library: `__future__`, `asyncio`, `collections`, `contextlib`, `dataclasses`, `pathlib`, `secrets`, `shutil`, `time`, `typing`, `urllib`
- Third party: `httpx`, `websockets`

## Larger workflow participation

Use this module in context through:

- [[Initialize a Vault]]
- [[Start a Learning Cycle]]
- [[Import Canonical Sources]]
- [[Inspect Persistent State]]

Static participation evidence comes from [[Reference/Modules/learnloop/cli/notebook|learnloop.cli.notebook]], [[Reference/Modules/learnloop/cli/notebook_browser|learnloop.cli.notebook_browser]].

The workflow notes own end-to-end sequencing; this reference owns only the module-level source map, contracts, and change surface.

## Tests that define behavior

- [tests/test_notebook_layout.py](../../../../../../tests/test_notebook_layout.py) — direct import
  - `test_the_cli_refuses_a_layout_run_without_a_browser_and_says_how_to_install_it`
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
