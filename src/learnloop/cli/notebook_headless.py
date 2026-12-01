"""A notebook run with no window: a session of the runtime, joined as a frame through its proxy, every message kept.

It lives beside the CLI adapter, not in the runtime: it is a frame's client over TCP to the session's own
``127.0.0.1`` proxy, and the runtime package itself never opens a connection but to a session's Unix socket.

The owner-side authoring harness reads the recording (which cells ran, their errors, outputs and timing); this
module reads none of it beyond what tells it a state has settled. It goes the way a learner's notebook goes: the
same sandbox, scope, proxy and supervisor, a frame's WebSocket and ``instantiate``, and the sidecar's own release of
held cells. Nothing runs the notebook as a plain script or ``app.run()``: marimo-only helpers (Hint, WidgetFlow)
raise outside a running session.

The states recorded, in order: ``locked`` (the notebook as shipped, held cells held) once per pass, each pass in a
fresh session; after the first pass, ``released`` (every held cell released through the host, in that session), so
an error behind a gate is seen too. Each state ends ``completed`` (a finished run and a quiet socket), ``timed_out``
(the budget passed), ``crashed`` (the server went away mid-run: the supervisor's restart is not waited for, the
session is stopped), ``failed_to_start`` or ``refused`` (the release was not accepted). Every session is closed
before this returns, whatever happened.
"""
from __future__ import annotations

import asyncio
import secrets
import shutil
import time
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

from learnloop.notebook_runtime import adapter, hostfiles, settings
from learnloop.notebook_runtime.sandbox import Limits, runtime_base_dir

# keep (machine safety): a headless run's wall-clock budget for each state it records (the notebook as shipped, then
# with its held cells released). A cell still running at the deadline is reported as unfinished, never waited for.
STATE_SECONDS = 120.0
# keep (guardrail, not a parameter): after a finished run with no cell queued or running, how long the socket must
# stay quiet before the state counts as settled. A release is two kernel requests (the config change, then the run),
# and the second run's messages follow the first's completion within milliseconds.
SETTLE_SECONDS = 0.5

LOCKED = "locked"
RELEASED = "released"
COMPLETED = "completed"
TIMED_OUT = "timed_out"
CRASHED = "crashed"
FAILED_TO_START = "failed_to_start"
REFUSED = "refused"

#: The runtime's vault key for headless sessions: no vault's session can be found under it, nor it under a vault's.
VAULT_KEY = "headless-authoring"


@dataclass
class StateRun:
    state: str
    pass_index: int
    outcome: str
    reason: str | None = None
    seconds: float = 0.0
    released: list[str] = field(default_factory=list)
    #: ``(seconds since the state began, the WebSocket message as marimo sent it)``, in arrival order.
    messages: list[tuple[float, str]] = field(default_factory=list)
    #: The session as the runtime reports it at the state's end: restarts, error, start seconds, memory.
    session: dict[str, Any] = field(default_factory=dict)


def run_headless(source: bytes, *, held: Sequence[str], limits: Limits, locked_passes: int,
                 state_seconds: float = STATE_SECONDS,
                 settle_seconds: float = SETTLE_SECONDS,
                 make_runtime: Callable[[Path], Any] | None = None) -> list[StateRun]:
    """Run ``source`` headlessly: ``locked_passes`` locked states in fresh sessions, and after the first, the
    ``released`` state when ``held`` names cells. Raises ``RuntimeUnavailable`` before anything starts where the
    sandbox cannot run."""

    from learnloop.notebook_runtime.runtime import NotebookRuntime

    base = runtime_base_dir() / f"headless-{secrets.token_hex(4)}"
    hostfiles.private_dir(base.parent)
    runtime = make_runtime(base) if make_runtime is not None else NotebookRuntime(base_dir=base)
    runs: list[StateRun] = []
    try:
        for index in range(locked_passes):
            runs.extend(_one_session(runtime, source, index, list(held) if index == 0 else [], limits,
                                     state_seconds, settle_seconds))
    finally:
        runtime.close()
        shutil.rmtree(base, ignore_errors=True)
    return runs


def _one_session(runtime: Any, source: bytes, index: int, held: list[str], limits: Limits, state_seconds: float,
                 settle_seconds: float) -> list[StateRun]:
    began = time.monotonic()
    view = runtime.open(vault_key=VAULT_KEY, owner=f"authoring:{index}", source=source, view="app", limits=limits,
                        idle_minutes=max(1, int(state_seconds // 60) + 1), max_sessions=1)
    session_id = view["session_id"]
    try:
        status = _wait_started(runtime, session_id, settings.READY_TIMEOUT_SECONDS)
        if status["state"] != "ready":
            return [StateRun(LOCKED, index, FAILED_TO_START, status.get("error") or f"the session is {status['state']}",
                             round(time.monotonic() - began, 3), session=_session_facts(status))]
        return asyncio.run(_frame(runtime, session_id, view["frame_url"], index, held, state_seconds,
                                  settle_seconds))
    finally:
        try:
            runtime.close_session(vault_key=VAULT_KEY, session_id=session_id)
        except Exception:  # noqa: BLE001 - runtime.close() stops whatever is left
            pass


def _wait_started(runtime: Any, session_id: str, timeout: float) -> dict[str, Any]:
    deadline = time.monotonic() + timeout
    while True:
        status = runtime.status(vault_key=VAULT_KEY, session_id=session_id)
        if status["state"] not in ("starting", "restarting") or time.monotonic() > deadline:
            return status
        time.sleep(0.05)


def _session_facts(status: dict[str, Any]) -> dict[str, Any]:
    return {key: status.get(key) for key in ("state", "restarts", "error", "start_seconds", "memory_bytes")}


async def _frame(runtime: Any, session_id: str, frame_url: str, index: int, held: list[str], state_seconds: float,
                 settle_seconds: float) -> list[StateRun]:
    """Join the session as a frame would (WebSocket, then ``instantiate``), record the locked state, then release
    the held cells through the runtime and record the released state."""

    import httpx
    import websockets

    url = urlparse(frame_url)
    base = url.path.rstrip("/")
    consumer = f"s_headless_{secrets.token_hex(4)}"
    loop = asyncio.get_running_loop()

    async def status() -> dict[str, Any]:
        return await loop.run_in_executor(None, lambda: runtime.status(vault_key=VAULT_KEY, session_id=session_id))

    runs: list[StateRun] = []
    async with httpx.AsyncClient(base_url=f"http://{settings.FRAME_HOST}:{url.port}", timeout=30) as client:
        async with websockets.connect(f"ws://{settings.FRAME_HOST}:{url.port}{base}/{adapter.WEBSOCKET}"
                                      f"?{adapter.SESSION_ID_PARAM}={consumer}", max_size=None) as ws:
            locked = StateRun(LOCKED, index, COMPLETED)
            began = time.monotonic()
            reply = await client.post(f"{base}/{adapter.INSTANTIATE}",
                                      json={"objectIds": [], "values": [], "autoRun": True},
                                      headers={adapter.SESSION_HEADER: consumer})
            if reply.status_code != 200:
                locked.outcome, locked.reason = REFUSED, f"marimo refused to instantiate ({reply.status_code})"
            else:
                locked.outcome, locked.reason = await _observe(ws, locked.messages, began, state_seconds,
                                                               settle_seconds)
            locked.seconds = round(time.monotonic() - began, 3)
            locked.session = _session_facts(await status())
            runs.append(locked)
            if not held or locked.outcome != COMPLETED:
                return runs
            released = StateRun(RELEASED, index, COMPLETED, released=list(held))
            began = time.monotonic()
            release = loop.run_in_executor(None, lambda: runtime.release(vault_key=VAULT_KEY, session_id=session_id,
                                                                         names=list(held)))
            observed = asyncio.ensure_future(_observe(ws, released.messages, began, state_seconds, settle_seconds))
            try:
                await release
            except Exception as exc:  # noqa: BLE001 - a refused release is the state's outcome
                observed.cancel()
                released.outcome, released.reason = REFUSED, f"{type(exc).__name__}: {exc}"
            else:
                released.outcome, released.reason = await observed
            released.seconds = round(time.monotonic() - began, 3)
            released.session = _session_facts(await status())
            runs.append(released)
    return runs


async def _observe(ws: Any, messages: list[tuple[float, str]], began: float, state_seconds: float,
                   settle_seconds: float) -> tuple[str, str | None]:
    """Keep every message until the state settles (a finished run, no cell queued or running, then a quiet socket),
    the budget passes, or the socket closes."""

    from websockets.exceptions import ConnectionClosed

    busy: set[str] = set()
    finished = False
    deadline = began + state_seconds
    while True:
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            return TIMED_OUT, f"still running after {state_seconds:g} s: {', '.join(sorted(busy)) or 'no cell'}"
        settled = finished and not busy
        try:
            message = await asyncio.wait_for(ws.recv(), min(remaining, settle_seconds) if settled else remaining)
        except asyncio.TimeoutError:
            if settled:
                return COMPLETED, None
            continue
        except ConnectionClosed as exc:
            code = exc.rcvd.code if exc.rcvd is not None else None
            return CRASHED, f"the notebook server closed the connection mid-run (close code {code})"
        if isinstance(message, bytes):
            message = message.decode("utf-8", errors="replace")
        messages.append((round(time.monotonic() - began, 4), message))
        progress = adapter.cell_progress(message)
        if progress is not None and progress[1] is not None:
            if progress[1] in ("queued", "running"):
                busy.add(progress[0])
            else:
                busy.discard(progress[0])
        elif adapter.is_completed_run(message):
            finished = True
