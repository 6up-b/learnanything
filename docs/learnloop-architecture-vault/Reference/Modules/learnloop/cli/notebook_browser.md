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
| Source lines | 392 |
| Owning package | [[Reference/Modules/learnloop/cli/_package|learnloop.cli]] |
| Architecture layer | `adapter` |
| Refactor status | `ACTIVE` |

## Public API

- `class BrowserUnavailable(RuntimeError)` ([source](../../../../../../src/learnloop/cli/notebook_browser.py), line 42) — No browser the layout check may run; the message says how to get one.
- `browsers_path() -> Path` ([source](../../../../../../src/learnloop/cli/notebook_browser.py), line 46)
- `install_hint(path: Path) -> str` ([source](../../../../../../src/learnloop/cli/notebook_browser.py), line 53)
- `headless_shell(path: Path) -> Path` ([source](../../../../../../src/learnloop/cli/notebook_browser.py), line 119) — The headless Chromium build this Playwright pins, under ``path`` (Playwright's own layout on Linux x86-64, the platform the notebook sandbox runs on).
- `kill_browser_processes(path: Path) -> list[int]` ([source](../../../../../../src/learnloop/cli/notebook_browser.py), line 156) — SIGKILL every process this process started (at any depth) whose program is under ``path`` (the browsers) or Playwright's driver: the fallback when a wedged browser does not close.
- `async browser_context(workdir: Path, viewport: Mapping[str, int]) -> AsyncIterator[Any]` ([source](../../../../../../src/learnloop/cli/notebook_browser.py), line 192) — An isolated headless Chromium (HOME, profile and temporary directory under ``workdir``, no WebRTC, nothing off loopback), closed on exit within the runtime's stop timeout, killed if it will not close.
- `check_browser(workdir: Path) -> str` ([source](../../../../../../src/learnloop/cli/notebook_browser.py), line 208) — Start and stop the browser once, before any sandbox starts; its version, or ``BrowserUnavailable``.
- `async settle(page: Any, budget_seconds: float) -> bool` ([source](../../../../../../src/learnloop/cli/notebook_browser.py), line 218) — Wait until the page's fonts are loaded, its finite animations have finished and two frames have been drawn; False when the budget ran out first, enforced here as well as in the page (a font that never loads, or a renderer that never draws, would otherwise hold the wait forever).
- `async measure_page(page: Any, probe: str, probe_args: Mapping[str, Any], quiet: Callable[[], Awaitable[bool]]) -> dict[str, Any]` ([source](../../../../../../src/learnloop/cli/notebook_browser.py), line 230) — The page's own facts and each cell's measurement, each cell scrolled into view and ``quiet`` awaited before it is measured (marimo renders a cell only once it is near the screen).
- `async measure_within(page: Any, probe: str, probe_args: Mapping[str, Any], quiet: Callable[[], Awaitable[bool]], seconds: float) -> dict[str, Any]` ([source](../../../../../../src/learnloop/cli/notebook_browser.py), line 250) — :func:`measure_page`, bounded by ``seconds`` on this side: a page that has not been measured by then is a measurement error (the record's ``layout_incomplete``), whatever the page is doing.
- `browser_frames(*, workdir: Path, viewport: Mapping[str, int], probe: str, probe_args: Mapping[str, Any], passes: Collection[int]) -> FrameOpener` ([source](../../../../../../src/learnloop/cli/notebook_browser.py), line 339) — An opener for :func:`learnloop.cli.notebook_headless.run_headless`: each session gets a fresh browser on one profile under ``workdir`` (so the second session's page loads marimo's assets from the cache), its states measured with ``probe`` (called with ``probe_args`` and an ``op`…

### Module constants

- `BROWSERS_ENV` ([src/learnloop/cli/notebook_browser.py](../../../../../../src/learnloop/cli/notebook_browser.py), line 37)
- `_CLOSED` ([src/learnloop/cli/notebook_browser.py](../../../../../../src/learnloop/cli/notebook_browser.py), line 38)
- `_ORIGIN` ([src/learnloop/cli/notebook_browser.py](../../../../../../src/learnloop/cli/notebook_browser.py), line 39)
- `_DEAD_PROXY` ([src/learnloop/cli/notebook_browser.py](../../../../../../src/learnloop/cli/notebook_browser.py), line 99)
- `_LAUNCH_ARGS` ([src/learnloop/cli/notebook_browser.py](../../../../../../src/learnloop/cli/notebook_browser.py), line 100)
- `NO_WEBRTC_JS` ([src/learnloop/cli/notebook_browser.py](../../../../../../src/learnloop/cli/notebook_browser.py), line 106)
- `_SETTLE_JS` ([src/learnloop/cli/notebook_browser.py](../../../../../../src/learnloop/cli/notebook_browser.py), line 326)

## Internal implementation anchors

- `async _playwright(path: Path, workdir: Path) -> AsyncIterator[Any]` ([source](../../../../../../src/learnloop/cli/notebook_browser.py), line 59)
- `_browser_env(workdir: Path) -> dict[str, str]` ([source](../../../../../../src/learnloop/cli/notebook_browser.py), line 86)
- `async _launch(playwright: Any, path: Path, workdir: Path, viewport: Mapping[str, int]) -> Any` ([source](../../../../../../src/learnloop/cli/notebook_browser.py), line 135)
- `class _PageFrame` ([source](../../../../../../src/learnloop/cli/notebook_browser.py), line 263)

## Who imports or calls it

> [!note] Static evidence boundary
> “Calls” below means a direct call through a statically imported name that the AST can resolve. Registry, entry-point, reflection, and string-based dispatch can add runtime consumers.

- [[Reference/Modules/learnloop/cli/notebook|learnloop.cli.notebook]] — imports `BrowserUnavailable`, `browser_frames`, `check_browser`; statically calls `browser_frames`, `check_browser`

## Dependencies

### LearnLoop dependencies

- [[Reference/Modules/learnloop/cli/notebook_headless|learnloop.cli.notebook_headless]] — imports `FrameClosed`, `FrameOpener`, `SETTLE_SECONDS`, `STATE_SECONDS`; calls `FrameClosed`
- [[Reference/Modules/learnloop/notebook_runtime/adapter|learnloop.notebook_runtime.adapter]] — imports `module`
- [[Reference/Modules/learnloop/notebook_runtime/settings|learnloop.notebook_runtime.settings]] — imports `module`

### Platform and third-party dependencies

- Standard library: `__future__`, `asyncio`, `collections`, `contextlib`, `json`, `os`, `pathlib`, `platform`, `pwd`, `re`, `signal`, `time`, `typing`, `urllib`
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
  - `test_a_measurement_that_never_returns_is_an_error_within_the_hosts_deadline`
  - `test_a_missing_browser_says_how_to_install_it`
  - `test_a_page_that_never_settles_is_measured_as_unsettled_within_its_budget`
  - `test_no_frame_of_the_page_can_start_webrtc_and_nothing_reaches_a_loopback_listener`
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
