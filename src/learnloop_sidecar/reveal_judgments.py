"""The reveal judgment of a shown tutor reply, started off the request path (``learnloop.attempts.reveal_verdict_job``).

The reply is already stored and returned when the job starts; nothing the job does reaches the reply. It runs on the
context's background jobs (a close cancels its request and joins it, bounded), and a failure is logged and dropped:
the display stays unjudged, the word count keeps deciding, and the next open's sweep takes it up while its window is
open. One sweep at a time per database in this process: a reload while a sweep runs starts none (and the claims keep
two executions in different processes from paying twice for one display). ``ctx.reveal_decider`` (vault -> Decider
client) replaces the configured route, and ``ctx.reveal_judgment_inline`` runs the job on the request's thread, for
tests.
"""

from __future__ import annotations

import logging
import threading
from collections.abc import Callable
from typing import Any

from learnloop_sidecar.background_jobs import background_jobs

LOG = logging.getLogger(__name__)

#: The databases a sweep of this process is running on.
_SWEEPING: set[str] = set()
_SWEEPING_LOCK = threading.Lock()


def _factory(ctx: Any, vault: Any) -> Callable[[], Any] | None:
    seam = getattr(ctx, "reveal_decider", None)
    return (lambda: seam(vault)) if seam is not None else None


def _envelope(vault: Any, repository: Any) -> Any:
    """The shared, durable daily envelope every reveal judgment is admitted under (the service's)."""

    from learnloop.source_retrieval.service_spend import daily_envelope

    return daily_envelope(vault, repository)


def _owner(ctx: Any) -> str:
    worker = getattr(ctx, "post_attempt_worker", None)
    owner = getattr(worker, "owner", None)
    if owner:
        return str(owner)
    from learnloop.ids import new_ulid

    return f"sidecar:{new_ulid()}"


def _run(ctx: Any, name: str, job: Callable[[Callable[[], bool]], None]) -> None:
    if getattr(ctx, "reveal_judgment_inline", False):
        job(lambda: False)
        return
    jobs = background_jobs(ctx)
    epoch = jobs.epoch()
    jobs.spawn(lambda: job(lambda: jobs.closed_since(epoch)), name=name, epoch=epoch)


def start(ctx: Any, vault: Any, repository: Any, event_id: str) -> None:
    """Judge one shown reply in the background from its recorded input (at the tag, on a practice item; else
    nothing). Never raises."""

    try:
        from learnloop.attempts.reveal_verdict_job import SpendDeferred, judge_display, judged_here

        if not judged_here(vault):
            return
        sqlite_path, factory, owner = repository.sqlite_path, _factory(ctx, vault), _owner(ctx)

        def job(_cancelled: Callable[[], bool]) -> None:
            from learnloop.db.repositories import Repository

            try:
                worker = Repository.attach(sqlite_path)
                judge_display(vault, worker, event_id, envelope=_envelope(vault, worker), client_factory=factory,
                              owner=owner)
            except SpendDeferred:
                LOG.info("reveal judgment of %s deferred: the daily envelope is spent", event_id)
            except Exception:  # noqa: BLE001 - the reply stands; the sweep takes the display up again
                LOG.warning("reveal judgment of %s failed", event_id, exc_info=True)

        _run(ctx, f"reveal-verdict-{event_id}", job)
    except Exception:  # noqa: BLE001 - never fails the reply
        LOG.warning("could not start the reveal judgment of %s", event_id, exc_info=True)


def sweep_at_open(ctx: Any) -> None:
    """At a vault's open: judge, in the background, the displays never judged whose window is still open."""

    vault, repository = getattr(ctx, "vault", None), getattr(ctx, "repository", None)
    if vault is None or repository is None:
        return
    try:
        from learnloop.attempts.reveal_verdict_job import judged_here, open_displays, sweep

        if not judged_here(vault) or not open_displays(vault, repository):
            return
        sqlite_path, factory, owner = repository.sqlite_path, _factory(ctx, vault), _owner(ctx)
        key = str(sqlite_path)
        with _SWEEPING_LOCK:
            if key in _SWEEPING:
                return
            _SWEEPING.add(key)

        def job(cancelled: Callable[[], bool]) -> None:
            from learnloop.db.repositories import Repository

            try:
                worker = Repository.attach(sqlite_path)
                sweep(vault, worker, envelope=_envelope(vault, worker), client_factory=factory, owner=owner,
                      cancelled=cancelled)
            except Exception:  # noqa: BLE001 - the next open sweeps again
                LOG.warning("reveal judgment sweep failed", exc_info=True)
            finally:
                with _SWEEPING_LOCK:
                    _SWEEPING.discard(key)

        try:
            _run(ctx, "reveal-verdict-sweep", job)
        except BaseException:
            with _SWEEPING_LOCK:
                _SWEEPING.discard(key)
            raise
    except Exception:  # noqa: BLE001 - never blocks opening the vault
        LOG.warning("could not start the reveal judgment sweep", exc_info=True)


__all__ = ["start", "sweep_at_open"]
