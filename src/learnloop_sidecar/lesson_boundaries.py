"""Teacher v2 TE8a: the desktop boundaries at which open lessons leave partial receipts (``teacher.open_lessons``).

Four of the desktop's own operations are boundaries: ``end_session``, ``start_session``, opening the vault and the
first ``get_daily_plan`` of a local day. Each calls :func:`at_boundary` once its own response is built, so the receipts
are maintenance after the operation, never part of it: they run only for the desktop's own requests on its primary
context (a phone's request or the phone host's attach writes none), in their own failure boundary. An ordinary failure
is logged by its kind and the next boundary writes what was missed. The writer fence's refusal (the vault was upgraded
while this process had it open) stops the maintenance at once, writing nothing more; it is logged, the operation's
completed response is returned as built, and the next request reloads the vault (the fence counted the refusal).
"""

from __future__ import annotations

import logging
from typing import Any

from learnloop.db import writer_fence

LOG = logging.getLogger(__name__)


def at_boundary(ctx: Any, vault: Any, repository: Any, boundary: str, *, clock: Any = None) -> None:
    """The open lessons' partial receipts at ``boundary`` (``open_lessons.BOUNDARIES``), after the operation's
    response is built; never raises."""

    if ctx.request_origin is not None or getattr(ctx, "secondary", False) or vault is None or repository is None:
        return
    try:
        from learnloop.teacher import open_lessons as OL
        from learnloop.teacher import service as LS

        LS.partial_receipts_at(vault, repository, boundary=boundary, origin=OL.DESKTOP, clock=clock,
                               spawn=_waiter_spawner(ctx))
    except writer_fence.WriterFenceRefusal:
        LOG.warning("lesson partial receipts stopped at the %s boundary: the vault was upgraded", boundary)
    except Exception as failure:  # noqa: BLE001 - maintenance after the operation never fails it
        LOG.warning("lesson partial receipts not written at the %s boundary: %s", boundary, type(failure).__name__)


def _waiter_spawner(ctx: Any) -> Any:
    """How a boundary that met a running lesson step starts its debt's waiter: a job of this context, so closing the
    context stops the wait (the debt stays in the database for the next admission or boundary)."""

    from learnloop_sidecar.background_jobs import background_jobs

    jobs = background_jobs(ctx)

    def spawn(target: Any, *, name: str) -> Any:
        epoch = jobs.epoch()
        return jobs.spawn(lambda: target(lambda: jobs.closed_since(epoch)), name=name, epoch=epoch)

    return spawn


__all__ = ["at_boundary"]
