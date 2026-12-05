"""A browser page as a notebook session's frame: the layout check's eyes (``learnloop notebook check --scope layout``).

Headless Chromium (Playwright, in the ``notebook`` extra) loads the session's frame URL through its proxy as the
workbench's frame does, so the page is the session's one frame: it instantiates the notebook itself, and every
WebSocket message marimo sends it reaches the headless runner as the socket frame's do, so a layout run records the
same run as ``--scope run``. Once a state has settled, the page is measured with the script the caller hands in (the
harness's probe); this module reads none of what it measures.

Isolation: the browser runs with a HOME, profile and temporary directory of its own under the caller's ``workdir``,
never the account's, and every request to another origin than the session's is aborted (and its origin recorded),
so nothing leaves the machine.

Finding the browser: Playwright's Chromium is a separate download. It is looked for in ``PLAYWRIGHT_BROWSERS_PATH``
when set, otherwise in the account's own Playwright cache (``~/.cache/ms-playwright`` of the account in the password
database, not of ``$HOME``, which checks run with an empty one). Where neither has the build this Playwright needs,
:class:`BrowserUnavailable` says how to install it; nothing falls back to another browser.
"""
from __future__ import annotations

import asyncio
import os
import pwd
import re
import time
from collections.abc import AsyncIterator, Awaitable, Callable, Collection, Mapping
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

from learnloop.cli.notebook_headless import SETTLE_SECONDS, STATE_SECONDS, FrameClosed, FrameOpener
from learnloop.notebook_runtime import adapter

BROWSERS_ENV = "PLAYWRIGHT_BROWSERS_PATH"
_CLOSED = object()
_ORIGIN = re.compile(r"\b(https?|wss?)://[^/\s'\")]+")


class BrowserUnavailable(RuntimeError):
    """No browser the layout check may run; the message says how to get one."""


def browsers_path() -> Path:
    configured = os.environ.get(BROWSERS_ENV)
    if configured:
        return Path(configured)
    return Path(pwd.getpwuid(os.getuid()).pw_dir) / ".cache" / "ms-playwright"


def install_hint(path: Path) -> str:
    return (f"Install Playwright's Chromium once with `{BROWSERS_ENV}={path} uv run --extra notebook playwright "
            f"install chromium`, or set {BROWSERS_ENV} to a directory that holds it.")


@asynccontextmanager
async def _playwright(path: Path, workdir: Path) -> AsyncIterator[Any]:
    try:
        from playwright.async_api import async_playwright
    except ImportError as exc:
        raise BrowserUnavailable("The layout check needs the notebook extra: uv sync --extra notebook.") from exc
    # Playwright's driver reads where its browsers are, and where its own temporary files go (it leaves an
    # artifacts directory behind there), from its environment when it starts, and only then.
    driver_env = {BROWSERS_ENV: str(path), "TMPDIR": str(_browser_env(workdir)["TMPDIR"])}
    previous = {name: os.environ.get(name) for name in driver_env}
    os.environ.update(driver_env)
    try:
        playwright = await async_playwright().start()
    finally:
        for name, value in previous.items():
            if value is None:
                os.environ.pop(name, None)
            else:
                os.environ[name] = value
    try:
        yield playwright
    finally:
        await playwright.stop()


def _browser_env(workdir: Path) -> dict[str, str]:
    home = workdir / "home"
    dirs = {"HOME": home, "XDG_CONFIG_HOME": home / ".config", "XDG_CACHE_HOME": home / ".cache",
            "XDG_DATA_HOME": home / ".local" / "share", "TMPDIR": home / "tmp"}
    for directory in dirs.values():
        directory.mkdir(parents=True, exist_ok=True, mode=0o700)
    return {**{name: str(value) for name, value in dirs.items()}, "PATH": os.environ.get("PATH", "/usr/bin:/bin"),
            "LANG": "C.UTF-8"}


async def _launch(playwright: Any, path: Path, workdir: Path, viewport: Mapping[str, int]) -> Any:
    try:
        return await playwright.chromium.launch_persistent_context(
            str(workdir / "profile"), headless=True, env=_browser_env(workdir), viewport=dict(viewport),
            device_scale_factor=1, color_scheme="light", locale="en-US", timezone_id="UTC",
            service_workers="block", accept_downloads=False,
            args=["--disable-background-networking", "--disable-component-update", "--disable-sync",
                  "--no-first-run", "--disable-default-apps"])
    except Exception as exc:  # noqa: BLE001 - Playwright raises its own Error for every launch failure
        text = str(exc)
        if "Executable doesn't exist" in text or "playwright install" in text:
            raise BrowserUnavailable(f"Playwright's Chromium is not in {path}. {install_hint(path)}") from exc
        raise BrowserUnavailable(f"Chromium did not start: {text.strip().splitlines()[0] if text.strip() else exc!r}"
                                 ) from exc


@asynccontextmanager
async def browser_context(workdir: Path, viewport: Mapping[str, int]) -> AsyncIterator[Any]:
    """An isolated headless Chromium (HOME, profile and temporary directory under ``workdir``), closed on exit."""

    path = browsers_path()
    async with _playwright(path, workdir) as playwright:
        context = await _launch(playwright, path, workdir, viewport)
        try:
            yield context
        finally:
            await context.close()


def check_browser(workdir: Path) -> str:
    """Start and stop the browser once, before any sandbox starts; its version, or ``BrowserUnavailable``."""

    async def probe() -> str:
        async with browser_context(workdir, {"width": 320, "height": 240}) as context:
            return context.browser.version if context.browser is not None else "unknown"

    return asyncio.run(probe())


async def settle(page: Any, budget_seconds: float) -> bool:
    """Wait until the page's fonts are loaded, its finite animations have finished and two frames have been drawn;
    False when the budget ran out first."""

    return bool(await page.evaluate(_SETTLE_JS, max(0, int(budget_seconds * 1000))))


async def measure_page(page: Any, probe: str, probe_args: Mapping[str, Any],
                       quiet: Callable[[], Awaitable[bool]]) -> dict[str, Any]:
    """The page's own facts and each cell's measurement, each cell scrolled into view and ``quiet`` awaited before
    it is measured (marimo renders a cell only once it is near the screen)."""

    args = dict(probe_args)
    settled = await quiet()
    facts = await page.evaluate(probe, {**args, "op": "page"})
    names = await page.evaluate(probe, {**args, "op": "cells"})
    cells = []
    for index, name in enumerate(names):
        await page.evaluate(probe, {**args, "op": "scroll", "index": index, "name": name})
        settled = await quiet() and settled
        cells.append(await page.evaluate(probe, {**args, "op": "measure", "index": index, "name": name}))
    return {"page": facts, "cells": cells, "settled": settled}


class _PageFrame:
    def __init__(self, page: Any, frame_url: str, messages: asyncio.Queue[Any], probe: str,
                 probe_args: Mapping[str, Any], network: dict[str, Any], passes: Collection[int]) -> None:
        self._page, self._url, self._messages = page, frame_url, messages
        self._probe, self._probe_args, self._network = probe, dict(probe_args), network
        self._passes = frozenset(passes)

    async def instantiate(self) -> str | None:
        """Load the page; it sends its own ``instantiate``, whose answer is the state's start."""

        def is_instantiate(response: Any) -> bool:
            return (response.request.method == "POST"
                    and urlparse(response.url).path.endswith("/" + adapter.INSTANTIATE))

        waiter = asyncio.ensure_future(self._page.wait_for_event("response", is_instantiate,
                                                                 timeout=STATE_SECONDS * 1000))
        try:
            response = await self._page.goto(self._url, wait_until="commit")
        except Exception as exc:  # noqa: BLE001 - a page that cannot load is the state's refusal
            waiter.cancel()
            return f"the frame page did not load: {type(exc).__name__}"
        if response is None or response.status != 200:
            waiter.cancel()
            return f"the frame page did not load ({response.status if response is not None else 'no response'})"
        try:
            reply = await waiter
        except Exception:  # noqa: BLE001 - Playwright's timeout
            return f"the page sent no instantiate within {STATE_SECONDS:g} s"
        return None if reply.status == 200 else f"marimo refused to instantiate ({reply.status})"

    async def recv(self) -> str:
        item = await self._messages.get()
        if item is _CLOSED:
            raise FrameClosed(None)
        return item

    async def observe(self, state: str, pass_index: int) -> Any:
        """The page's own facts and each cell's measurement, every cell scrolled into view and the page quiet
        first. A failure is the measurement's, kept as its error; the run is not failed by it here."""

        if pass_index not in self._passes:
            return None
        # Measuring a state may take as long as running it did, and no longer.
        deadline = time.monotonic() + STATE_SECONDS
        try:
            measured = await measure_page(self._page, self._probe, self._probe_args, lambda: self._quiet(deadline))
        except Exception as exc:  # noqa: BLE001 - a page that cannot be measured is a gap in the record
            return {"error": f"{type(exc).__name__}: {str(exc).strip().splitlines()[0] if str(exc).strip() else ''}"}
        return {**measured, "refused_origins": sorted(self._network["refused"]),
                "console_errors": self._network["console_errors"]}

    async def _quiet(self, deadline: float) -> bool:
        """No request in flight for the runner's settle time, then :func:`settle`; False when the deadline came
        first."""

        network = self._network
        while time.monotonic() < deadline:
            if not network["in_flight"] and time.monotonic() - network["last"] >= SETTLE_SECONDS:
                break
            await asyncio.sleep(min(SETTLE_SECONDS / 5, max(0.0, deadline - time.monotonic())))
        else:
            return False
        return await settle(self._page, deadline - time.monotonic())


_SETTLE_JS = r"""
async (budget) => {
  const until = performance.now() + budget;
  await document.fonts.ready;
  const finite = () => document.getAnimations().filter(a => a.playState === 'running'
    && a.effect && a.effect.getComputedTiming().endTime !== Infinity);
  while (finite().length && performance.now() < until) await new Promise(r => setTimeout(r, 50));
  await new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)));
  return finite().length === 0;
}
"""


def browser_frames(*, workdir: Path, viewport: Mapping[str, int], probe: str, probe_args: Mapping[str, Any],
                   passes: Collection[int]) -> FrameOpener:
    """An opener for :func:`learnloop.cli.notebook_headless.run_headless`: each session gets a fresh browser on one
    profile under ``workdir`` (so the second session's page loads marimo's assets from the cache), its states measured
    with ``probe`` (called with ``probe_args`` and an ``op``) in the passes named."""

    @asynccontextmanager
    async def open_frame(frame_url: str) -> AsyncIterator[_PageFrame]:
        origin = "{0.scheme}://{0.netloc}".format(urlparse(frame_url))
        messages: asyncio.Queue[Any] = asyncio.Queue()
        network: dict[str, Any] = {"in_flight": {}, "last": time.monotonic(), "refused": set(), "console_errors": 0}

        def on_websocket(ws: Any) -> None:
            if urlparse(ws.url).path.rstrip("/").endswith("/" + adapter.WEBSOCKET):
                ws.on("framereceived", lambda payload: messages.put_nowait(
                    payload if isinstance(payload, str) else payload.decode("utf-8", errors="replace")))
                ws.on("close", lambda _ws: messages.put_nowait(_CLOSED))

        def started(request: Any) -> None:
            network["in_flight"][id(request)] = request.url
            network["last"] = time.monotonic()

        def answered(request: Any) -> None:
            # A request counts as done once its answer arrived: marimo's page holds its health check's body open.
            network["in_flight"].pop(id(request), None)
            network["last"] = time.monotonic()

        def on_console(message: Any) -> None:
            if message.type == "error":
                network["console_errors"] += 1
                # A request the frame's CSP refused never reaches the router; the console names its origin.
                network["refused"].update(match.group(0) for match in _ORIGIN.finditer(message.text)
                                          if urlparse(match.group(0)).netloc != urlparse(origin).netloc)

        async def same_origin_only(route: Any) -> None:
            url = route.request.url
            if url.startswith(origin + "/") or url == origin:
                await route.continue_()
            else:
                network["refused"].add("{0.scheme}://{0.netloc}".format(urlparse(url)))
                await route.abort("blockedbyclient")

        async with browser_context(workdir, viewport) as context:
            await context.route("**/*", same_origin_only)
            page = context.pages[0] if context.pages else await context.new_page()
            page.on("websocket", on_websocket)
            page.on("request", started)
            page.on("response", lambda response: answered(response.request))
            page.on("requestfinished", answered)
            page.on("requestfailed", answered)
            page.on("console", on_console)
            yield _PageFrame(page, frame_url, messages, probe, probe_args, network, passes)

    return open_frame
