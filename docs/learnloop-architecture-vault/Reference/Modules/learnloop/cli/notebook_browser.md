---
title: "learnloop.cli.notebook_browser"
type: "module-reference"
status: "current"
refactor_status: "ACTIVE"
version: "1.0.0"
source_path: "src/learnloop/cli/notebook_browser.py"
source_paths:
  - "src/learnloop/cli/notebook_browser.py"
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
  - "learnloop.cli.notebook_browser module"
  - "src/learnloop/cli/notebook_browser.py"
tags:
  - "docs/module"
  - "architecture/reference"
  - "refactor/active"
  - "layer/adapter"
  - "package/learnloop-cli"
---

# `learnloop.cli.notebook_browser`

> [!info] Generated source reference
> Facts in this note are generated from the Python AST and repository tests, at the commit in [[Reference/_generated|Generated Reference Provenance]]. Purpose and change guidance are conservative inferences from those facts. Regenerate with `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_generate.py`; do not hand-edit generated sections.

Up: [[Reference/Modules/learnloop/cli/_package|learnloop.cli]] · Root: [[Module Catalog]] · Jump to [[#Public API|API]], [[#Who imports or calls it|callers]], [[#Tests that define behavior|tests]], or [[#Modification guidance|change guidance]].

## Why this module exists

`learnloop.cli.notebook_browser` exists within [[Reference/Modules/learnloop/cli/_package|learnloop.cli]] to own the behavior summarized by its module contract: A browser page as a notebook session's frame: the layout check's eyes (``learnloop notebook check --scope layout``).

The authoritative system-level explanation remains in [[Architecture Overview]]; this note records where this source module participates rather than restating those concepts.

^module-purpose

## Source facts

| Fact | Value |
|---|---|
| Source | [src/learnloop/cli/notebook_browser.py](../../../../../../src/learnloop/cli/notebook_browser.py) |
| Source lines | 284 |
| Owning package | [[Reference/Modules/learnloop/cli/_package|learnloop.cli]] |
| Architecture layer | `adapter` |
| Refactor status | `ACTIVE` |

## Public API

- `class BrowserUnavailable(RuntimeError)` ([source](../../../../../../src/learnloop/cli/notebook_browser.py), line 39) — No browser the layout check may run; the message says how to get one.
- `browsers_path() -> Path` ([source](../../../../../../src/learnloop/cli/notebook_browser.py), line 43)
- `install_hint(path: Path) -> str` ([source](../../../../../../src/learnloop/cli/notebook_browser.py), line 50)
- `async browser_context(workdir: Path, viewport: Mapping[str, int]) -> AsyncIterator[Any]` ([source](../../../../../../src/learnloop/cli/notebook_browser.py), line 107) — An isolated headless Chromium (HOME, profile and temporary directory under ``workdir``), closed on exit.
- `check_browser(workdir: Path) -> str` ([source](../../../../../../src/learnloop/cli/notebook_browser.py), line 119) — Start and stop the browser once, before any sandbox starts; its version, or ``BrowserUnavailable``.
- `async settle(page: Any, budget_seconds: float) -> bool` ([source](../../../../../../src/learnloop/cli/notebook_browser.py), line 129) — Wait until the page's fonts are loaded, its finite animations have finished and two frames have been drawn; False when the budget ran out first.
- `async measure_page(page: Any, probe: str, probe_args: Mapping[str, Any], quiet: Callable[[], Awaitable[bool]]) -> dict[str, Any]` ([source](../../../../../../src/learnloop/cli/notebook_browser.py), line 136) — The page's own facts and each cell's measurement, each cell scrolled into view and ``quiet`` awaited before it is measured (marimo renders a cell only once it is near the screen).
- `browser_frames(*, workdir: Path, viewport: Mapping[str, int], probe: str, probe_args: Mapping[str, Any], passes: Collection[int]) -> FrameOpener` ([source](../../../../../../src/learnloop/cli/notebook_browser.py), line 231) — An opener for :func:`learnloop.cli.notebook_headless.run_headless`: each session gets a fresh browser on one profile under ``workdir`` (so the second session's page loads marimo's assets from the cache), its states measured with ``probe`` (called with ``probe_args`` and an ``op`…

### Module constants

- `BROWSERS_ENV` ([src/learnloop/cli/notebook_browser.py](../../../../../../src/learnloop/cli/notebook_browser.py), line 34)
- `_CLOSED` ([src/learnloop/cli/notebook_browser.py](../../../../../../src/learnloop/cli/notebook_browser.py), line 35)
- `_ORIGIN` ([src/learnloop/cli/notebook_browser.py](../../../../../../src/learnloop/cli/notebook_browser.py), line 36)
- `_SETTLE_JS` ([src/learnloop/cli/notebook_browser.py](../../../../../../src/learnloop/cli/notebook_browser.py), line 218)

## Internal implementation anchors

- `async _playwright(path: Path, workdir: Path) -> AsyncIterator[Any]` ([source](../../../../../../src/learnloop/cli/notebook_browser.py), line 56)
- `_browser_env(workdir: Path) -> dict[str, str]` ([source](../../../../../../src/learnloop/cli/notebook_browser.py), line 80)
- `async _launch(playwright: Any, path: Path, workdir: Path, viewport: Mapping[str, int]) -> Any` ([source](../../../../../../src/learnloop/cli/notebook_browser.py), line 90)
- `class _PageFrame` ([source](../../../../../../src/learnloop/cli/notebook_browser.py), line 153)

## Who imports or calls it

> [!note] Static evidence boundary
> “Calls” below means a direct call through a statically imported name that the AST can resolve. Registry, entry-point, reflection, and string-based dispatch can add runtime consumers.

- [[Reference/Modules/learnloop/cli/notebook|learnloop.cli.notebook]] — imports `BrowserUnavailable`, `browser_frames`, `check_browser`; statically calls `browser_frames`, `check_browser`

## Dependencies

### LearnLoop dependencies

- [[Reference/Modules/learnloop/cli/notebook_headless|learnloop.cli.notebook_headless]] — imports `FrameClosed`, `FrameOpener`, `SETTLE_SECONDS`, `STATE_SECONDS`; calls `FrameClosed`
- [[Reference/Modules/learnloop/notebook_runtime/adapter|learnloop.notebook_runtime.adapter]] — imports `module`

### Platform and third-party dependencies

- Standard library: `__future__`, `asyncio`, `collections`, `contextlib`, `os`, `pathlib`, `pwd`, `re`, `time`, `typing`, `urllib`
- Third party: `playwright`

## Larger workflow participation

Use this module in context through:

- [[Initialize a Vault]]
- [[Start a Learning Cycle]]
- [[Import Canonical Sources]]
- [[Inspect Persistent State]]

Static participation evidence comes from [[Reference/Modules/learnloop/cli/notebook|learnloop.cli.notebook]].

The workflow notes own end-to-end sequencing; this reference owns only the module-level source map, contracts, and change surface.

## Tests that define behavior

- [tests/test_notebook_layout.py](../../../../../../tests/test_notebook_layout.py) — direct import
  - `test_the_cli_refuses_a_layout_run_without_a_browser_and_says_how_to_install_it`
- [tests/test_notebook_layout_browser.py](../../../../../../tests/test_notebook_layout_browser.py) — direct import
  - `test_a_missing_browser_says_how_to_install_it`
  - `test_the_driver_leaves_nothing_in_the_callers_temporary_directory`
- [tests/test_notebook_layout_sandbox.py](../../../../../../tests/test_notebook_layout_sandbox.py) — direct import

## Modification guidance

- Change request/response adaptation or presentation here. Put reusable learning policy in its domain package, not in the adapter.
- Run the directly importing tests below, then the architecture/import-linter checks when imports or public ownership change.

### Regeneration and review checklist

1. Modify [src/learnloop/cli/notebook_browser.py](../../../../../../src/learnloop/cli/notebook_browser.py) and its owning tests.
2. Regenerate [[Module Catalog]] so imports, symbols, source provenance, and test anchors remain current.
3. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_validate.py`.
4. If ownership or workflow behavior changed, update the linked canonical concept or workflow note—not a duplicate explanation here.
