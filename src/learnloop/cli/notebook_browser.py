"""A browser page as a notebook session's frame: the layout check's eyes (``learnloop notebook check --scope layout``).

Headless Chromium (Playwright, in the ``notebook`` extra) loads the session's frame URL through its proxy as the
workbench's frame does, so the page is the session's one frame: it instantiates the notebook itself, and every
WebSocket message marimo sends it reaches the headless runner as the socket frame's do, so a layout run records the
same run as ``--scope run``. Once a state has settled, the page is measured with the script the caller hands in (the
harness's probe); this module reads none of what it measures.

Isolation: the browser runs with a HOME, profile and temporary directory of its own under the caller's ``workdir``,
never the account's. Its network: every HTTP request to another origin than the session's is aborted (and its
origin recorded); WebRTC, which Playwright's router never sees, is removed from every frame's document before the
page's own scripts run (:data:`NO_WEBRTC_JS`, the enforcement the regression test rests on); anything else that would
leave loopback goes to a dead proxy. It is not a network namespace.

Finding the browser: Playwright's Chromium is a separate download. It is looked for in ``PLAYWRIGHT_BROWSERS_PATH``
when set, otherwise in the account's own Playwright cache (``~/.cache/ms-playwright`` of the account in the password
database, not of ``$HOME``, which checks run with an empty one), and launched by its path, so nothing is written
there. Where it is missing, :class:`BrowserUnavailable` says how to install it; nothing falls back to another
browser. Every wait is bounded on this side, and a browser that will not close is killed.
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
from learnloop.notebook_runtime import adapter, settings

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
        try:
            await asyncio.wait_for(playwright.stop(), settings.STOP_TIMEOUT_SECONDS)
        except Exception:  # noqa: BLE001 - a driver that will not stop is killed below
            kill_browser_processes(path)


def _browser_env(workdir: Path) -> dict[str, str]:
    home = workdir / "home"
    dirs = {"HOME": home, "XDG_CONFIG_HOME": home / ".config", "XDG_CACHE_HOME": home / ".cache",
            "XDG_DATA_HOME": home / ".local" / "share", "TMPDIR": home / "tmp"}
    for directory in dirs.values():
        directory.mkdir(parents=True, exist_ok=True, mode=0o700)
    return {**{name: str(value) for name, value in dirs.items()}, "PATH": os.environ.get("PATH", "/usr/bin:/bin"),
            "LANG": "C.UTF-8"}


#: Where a request that would leave loopback goes: a closed loopback port. Playwright's router already aborts other
#: origins' HTTP; the proxy also takes what the router never sees and the browser proxies (TURN over TCP). A second
#: layer only: with WebRTC left in the page, this headless build still sent STUN to a loopback server.
_DEAD_PROXY = {"server": "http://127.0.0.1:9", "bypass": "127.0.0.1,localhost"}
_LAUNCH_ARGS = ["--disable-background-networking", "--disable-component-update", "--disable-sync", "--no-first-run",
                "--disable-default-apps",
                # Chromium's policy for WebRTC's UDP outside a proxy (a second layer, as above).
                "--force-webrtc-ip-handling-policy=disable_non_proxied_udp"]
#: Run in every frame's document before its own scripts: the page gets no WebRTC to start (model-written widget
#: JavaScript runs in it by design, and ICE gathering is network traffic Playwright's router does not see).
NO_WEBRTC_JS = r"""
(() => {
  for (const name of Object.getOwnPropertyNames(globalThis)) {
    if (/^(webkit)?RTC/.test(name)) {
      try { delete globalThis[name]; } catch (e) {}
      try { Object.defineProperty(globalThis, name, {value: undefined, writable: false, configurable: false}); }
      catch (e) {}
    }
  }
})();
"""


def headless_shell(path: Path) -> Path:
    """The headless Chromium build this Playwright pins, under ``path`` (Playwright's own layout on Linux x86-64, the
    platform the notebook sandbox runs on)."""

    import json
    import platform

    import playwright

    if platform.system() != "Linux" or platform.machine() not in ("x86_64", "AMD64"):
        raise BrowserUnavailable("The layout check's browser is set up for Linux x86-64 only.")
    browsers = json.loads((Path(playwright.__file__).parent / "driver" / "package" / "browsers.json").read_text())
    revision = next(b["revision"] for b in browsers["browsers"] if b["name"] == "chromium-headless-shell")
    return path / f"chromium_headless_shell-{revision}" / "chrome-headless-shell-linux64" / "chrome-headless-shell"


async def _launch(playwright: Any, path: Path, workdir: Path, viewport: Mapping[str, int]) -> Any:
    # Launched by its path, which Playwright then does not "validate": that validation writes a marker file into the
    # account's browser cache whenever the last one is over 30 days old. The headless shell, as Playwright's own
    # headless launch would pick; full Chrome also keeps a singleton socket whose path a deep TMPDIR overflows.
    executable = headless_shell(path)
    if not executable.is_file():
        raise BrowserUnavailable(f"Playwright's Chromium is not in {path}. {install_hint(path)}")
    try:
        context = await playwright.chromium.launch_persistent_context(
            str(workdir / "profile"), executable_path=str(executable), headless=True, env=_browser_env(workdir),
            viewport=dict(viewport), device_scale_factor=1, color_scheme="light", locale="en-US",
            timezone_id="UTC", service_workers="block", accept_downloads=False, proxy=_DEAD_PROXY,
            args=_LAUNCH_ARGS)
    except Exception as exc:  # noqa: BLE001 - Playwright raises its own Error for every launch failure
        text = str(exc)
        raise BrowserUnavailable(f"Chromium did not start: {text.strip().splitlines()[0] if text.strip() else exc!r}"
                                 ) from exc
    await context.add_init_script(NO_WEBRTC_JS)
    return context


def kill_browser_processes(path: Path) -> list[int]:
    """SIGKILL every process this process started (at any depth) whose program is under ``path`` (the browsers) or
    Playwright's driver: the fallback when a wedged browser does not close. The pids killed."""

    import signal

    import playwright

    roots = (Path(path).resolve(), Path(playwright.__file__).resolve().parent)
    parents: dict[int, int] = {}
    for entry in Path("/proc").iterdir():
        if entry.name.isdigit():
            try:
                parents[int(entry.name)] = int((entry / "stat").read_text().rsplit(")", 1)[1].split()[1])
            except (OSError, IndexError, ValueError):
                continue
    mine, frontier = set(), {os.getpid()}
    while frontier:
        frontier = {pid for pid, parent in parents.items() if parent in frontier and pid not in mine}
        mine |= frontier
    killed = []
    for pid in sorted(mine):
        try:
            program = Path(os.readlink(f"/proc/{pid}/exe")).resolve()
        except OSError:
            continue
        if any(program.is_relative_to(root) for root in roots):
            try:
                os.kill(pid, signal.SIGKILL)
                killed.append(pid)
            except ProcessLookupError:
                pass
    return killed


@asynccontextmanager
async def browser_context(workdir: Path, viewport: Mapping[str, int]) -> AsyncIterator[Any]:
    """An isolated headless Chromium (HOME, profile and temporary directory under ``workdir``, no WebRTC, nothing off
    loopback), closed on exit within the runtime's stop timeout, killed if it will not close."""

    path = browsers_path()
    async with _playwright(path, workdir) as playwright:
        context = await _launch(playwright, path, workdir, viewport)
        try:
            yield context
        finally:
            try:
                await asyncio.wait_for(context.close(), settings.STOP_TIMEOUT_SECONDS)
            except Exception:  # noqa: BLE001 - a browser that will not close is killed
                kill_browser_processes(path)


def check_browser(workdir: Path) -> str:
    """Start and stop the browser once, before any sandbox starts; its version, or ``BrowserUnavailable``."""

    async def probe() -> str:
        async with browser_context(workdir, {"width": 320, "height": 240}) as context:
            return context.browser.version if context.browser is not None else "unknown"

    return asyncio.run(probe())


async def settle(page: Any, budget_seconds: float) -> bool:
    """Wait until the page's fonts are loaded, its finite animations have finished and two frames have been drawn;
    False when the budget ran out first, enforced here as well as in the page (a font that never loads, or a renderer
    that never draws, would otherwise hold the wait forever)."""

    budget = max(0.0, budget_seconds)
    try:
        return bool(await asyncio.wait_for(page.evaluate(_SETTLE_JS, int(budget * 1000)), budget))
    except asyncio.TimeoutError:
        return False


async def measure_page(page: Any, probe: str, probe_args: Mapping[str, Any],
                       quiet: Callable[[], Awaitable[bool]]) -> dict[str, Any]:
    """The page's own facts and each cell's measurement, each cell scrolled into view and ``quiet`` awaited before
    it is measured (marimo renders a cell only once it is near the screen). Each cell says whether the page was
    quiet when it was measured (``settled``); one that was not is not a measurement the checks accept."""

    args = dict(probe_args)
    settled = await quiet()
    facts = await page.evaluate(probe, {**args, "op": "page"})
    names = await page.evaluate(probe, {**args, "op": "cells"})
    cells = []
    for index, name in enumerate(names):
        await page.evaluate(probe, {**args, "op": "scroll", "index": index, "name": name})
        ready = await quiet()
        settled = settled and ready
        cell = await page.evaluate(probe, {**args, "op": "measure", "index": index, "name": name})
        cells.append({**cell, "settled": ready})
    return {"page": facts, "cells": cells, "settled": settled}


async def measure_within(page: Any, probe: str, probe_args: Mapping[str, Any],
                         quiet: Callable[[], Awaitable[bool]], seconds: float) -> dict[str, Any]:
    """:func:`measure_page`, bounded by ``seconds`` on this side: a page that has not been measured by then is a
    measurement error (the record's ``layout_incomplete``), whatever the page is doing."""

    try:
        return await asyncio.wait_for(measure_page(page, probe, probe_args, quiet), seconds)
    except asyncio.TimeoutError:
        return {"error": f"the page was not measured within {seconds:g} s", "timed_out": True}
    except Exception as exc:  # noqa: BLE001 - a page that cannot be measured is a gap in the record
        return {"error": f"{type(exc).__name__}: {str(exc).strip().splitlines()[0] if str(exc).strip() else ''}"}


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
        measured = await measure_within(self._page, self._probe, self._probe_args, lambda: self._quiet(deadline),
                                        STATE_SECONDS)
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
