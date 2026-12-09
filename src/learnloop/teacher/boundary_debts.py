"""A desktop boundary that meets a running lesson step becomes a durable debt.

The open lessons' partial receipts (``teacher.open_lessons``) are written at four desktop boundaries. A receipt reads a
lesson's journal and commits retention checks from it, so it must not land beside a step that is still appending to
that journal. A boundary therefore tries the vault's lesson lock **shared**, without waiting:

* free: it writes as before (repaying first any debt still outstanding, in the same pass);
* held by a step: it inserts one ``lesson_boundary_debts`` row and returns at once, and starts a **waiter**: a
  background thread that blocks on the shared lock, holding nothing else, and repays the debt when the step lets go,
  with no further request needed.

Every exclusive admission (``teacher.service``) repays outstanding debts after its item inventory and before its step's
first write, so no later step can overtake a debt; the next boundary repays them too. Whichever comes first repays a
debt: the receipts it writes and the rows it marks repaid commit in one transaction, and a drain whose marks change no
row writes nothing, so a debt is repaid once.

**The admission handshake.** A failed shared attempt and the debt's insert are two acts, and an admission could fall
between them; both sides therefore take the short admission lock first (``step_lock.admission``). Held across "try
shared; on failure insert and commit the debt", and across "take the lesson lock exclusively", so every debt whose
boundary failed its attempt is committed before the next admission takes the lesson lock and reads the debts.

The debt lives in the vault's database: it survives the recording context, a vault switch (the next opening of the
vault is a boundary, which repays it) and process death. A lesson closed meanwhile is skipped (its close committed its
nodes). A receipt means what it meant before: what had landed when it is written, dated from the lesson's own last
activity, never backdated. A rebuild or replay never drains a debt (nothing there calls this module).
"""

from __future__ import annotations

import logging
import threading
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from learnloop.clock import Clock, utc_now_iso
from learnloop.db.stores import lesson_boundary_debts as store
from learnloop.teacher import step_lock as SL

LOG = logging.getLogger(__name__)

#: Who repaid a debt (``drained_by``).
BY_WAITER = "waiter"
BY_ADMISSION = "admission"
BY_BOUNDARY = "boundary"
#: The lesson lock's holder kind while a boundary or its waiter holds it shared.
HOLDER_KIND = "lesson.boundary"


@dataclass(frozen=True)
class Receipts:
    """How the lesson service writes partial receipts, handed in by it (``teacher.service.PARTIAL_RECEIPTS``) so this
    module never imports the service: ``owed(repository, lesson_id)``, read without a write transaction; ``write(vault,
    repository, lesson_id, boundary=, origin=, clock=)``, one lesson in its own transaction; and
    ``write_in_transaction(vault, loaded, repository, lesson_id, boundary=, clock=)``, inside the caller's."""

    owed: Callable[..., bool]
    write: Callable[..., bool]
    write_in_transaction: Callable[..., bool]


def outstanding(repository: Any) -> list[dict[str, Any]]:
    with repository.connection() as connection:
        return store.outstanding(connection)


def record(repository: Any, *, boundary: str, origin: str | None, clock: Clock | None = None) -> str:
    """One debt, in its own short transaction."""

    with repository.atomic():
        return store.insert(repository.connection(), boundary=boundary, origin=origin, recorded_at=utc_now_iso(clock))


def drain(vault: Any, repository: Any, *, by: str, receipts: Receipts,
          clock: Clock | None = None) -> list[str] | None:
    """Repay every outstanding debt: each open lesson's partial receipt and the debts' repaid marks, in one transaction.
    The caller holds the lesson lock (shared or exclusive), so no step appends to a journal meanwhile. Returns the
    lessons a receipt was written for, or None when there was nothing to repay (none outstanding, or another drain
    marked them first: then this one writes nothing).

    Each lesson's receipt is its own savepoint: an ordinary failure of one is logged by the lesson and the failure's
    kind and the others are written (the next boundary writes what was missed, as before); the writer fence's refusal
    is not caught and rolls the whole drain back, its debts with it."""

    from learnloop.teacher import inventory as IV
    from learnloop.teacher import open_lessons as OL

    debts = outstanding(repository)
    if not debts:
        return None
    origin = next((debt["origin"] for debt in debts if debt["origin"]), OL.DESKTOP)
    if not OL.may_write(vault, repository, origin):
        return None
    with repository.connection() as connection:
        lesson_ids = [str(row[0]) for row in connection.execute(
            "SELECT id, algorithm_version FROM lessons WHERE closed_at IS NULL ORDER BY opened_at, id").fetchall()
            if OL.lesson_on({"algorithm_version": row[1]})]
    owed = [lesson_id for lesson_id in lesson_ids if receipts.owed(repository, lesson_id)]
    # The items are read before the write transaction: parsing every item file must not hold SQLite's writer.
    loaded = IV.at_boundary(vault) if owed else None
    boundary = str(debts[0]["boundary"])
    written: list[str] = []
    with repository.atomic():
        if not store.claim(repository.connection(), [debt["id"] for debt in debts], by=by, at=utc_now_iso(clock)):
            return None
        for lesson_id in owed:
            try:
                with repository.atomic():
                    if receipts.write_in_transaction(vault, loaded, repository, lesson_id, boundary=boundary,
                                                     clock=clock):
                        written.append(lesson_id)
            except Exception as failure:  # noqa: BLE001 - retried at the next boundary; the fence's refusal is not caught
                LOG.warning("lesson %s partial receipt not written repaying a boundary debt: %s", lesson_id,
                            type(failure).__name__)
    return written


def at_boundary(vault: Any, repository: Any, *, boundary: str, origin: str | None, receipts: Receipts,
                clock: Clock | None = None, spawn: Callable[..., Any] | None = None) -> list[str]:
    """A desktop boundary's partial receipts (module docstring); the lessons written now. Nothing without the writer's
    authority. Beside a running step: a debt and its waiter, and nothing written now."""

    from learnloop.teacher import open_lessons as OL

    if not OL.may_write(vault, repository, origin):
        return []
    try:
        SL.check_order(repository)
    except SL.LockOrderViolation:
        # Called inside a lock the lesson lock comes after (a workbench submit starts its practice session, and so this
        # boundary, under the vault mutation lock): it cannot ask whether a step runs, so it leaves its receipts to a
        # waiter, which takes the lesson lock in order on its own thread, holding nothing else.
        record(repository, boundary=boundary, origin=origin, clock=clock)
        start_waiter(vault, repository, receipts=receipts, clock=clock, spawn=spawn)
        return []
    token: SL.StepToken | None = None
    debt: str | None = None
    try:
        with SL.admission(repository):
            try:
                token = SL.acquire(repository, mode=SL.SHARED, wait_s=0, kind=HOLDER_KIND)
            except SL.LessonBusy:
                debt = record(repository, boundary=boundary, origin=origin, clock=clock)
    except SL.StepLockUnavailable:
        # The lock file cannot be opened: every lesson step is refused, so none can be appending a journal now.
        return OL.write_at_boundary(vault, repository, origin=origin, boundary=boundary,
                                    writer=receipts.write, clock=clock)
    if debt is not None:
        start_waiter(vault, repository, receipts=receipts, clock=clock, spawn=spawn)
        return []
    assert token is not None
    try:
        repaid = drain(vault, repository, by=BY_BOUNDARY, receipts=receipts, clock=clock)
        if repaid is not None:
            # The drain wrote every lesson owed a receipt now; one more pass would find nothing new.
            return repaid
        return OL.write_at_boundary(vault, repository, origin=origin, boundary=boundary,
                                    writer=receipts.write, clock=clock)
    finally:
        token.release()


def wait_and_drain(vault: Any, repository: Any, *, receipts: Receipts, clock: Clock | None = None,
                   cancelled: Callable[[], bool] | None = None) -> list[str] | None:
    """The waiter's work: block on the lesson lock held shared, holding nothing else, until the step that kept the
    boundary out lets go, then repay what is still outstanding (an admission or a boundary may have repaid it first).
    Stopped while waiting (its context closed), it writes nothing: the debt stays for the next drain."""

    try:
        token = SL.acquire(repository, mode=SL.SHARED, wait_s=None, kind=HOLDER_KIND, cancelled=cancelled)
    except (SL.StepWaitCancelled, SL.StepLockUnavailable):
        return None
    try:
        return drain(vault, repository, by=BY_WAITER, receipts=receipts, clock=clock)
    finally:
        token.release()


def start_waiter(vault: Any, repository: Any, *, receipts: Receipts, clock: Clock | None = None,
                 spawn: Callable[..., Any] | None = None) -> Any:
    """Start :func:`wait_and_drain` in the background. ``spawn(target, name=...)`` is the recording context's job
    starter (the sidecar's, which cancels it when the context closes); without one, a daemon thread that writes under
    the vault scope it was started in."""

    def run(cancelled: Callable[[], bool] | None = None) -> None:
        try:
            wait_and_drain(vault, repository, receipts=receipts, clock=clock, cancelled=cancelled)
        except Exception as failure:  # noqa: BLE001 - the debt stays outstanding for the next drain
            LOG.warning("a boundary debt's waiter stopped: %s", type(failure).__name__)

    if spawn is not None:
        return spawn(run, name="lesson-boundary-debt-waiter")
    from learnloop.db import writer_fence

    scope = writer_fence.current_scope()

    def target() -> None:
        with writer_fence.restored_scope(scope):
            run()

    thread = threading.Thread(target=target, name="lesson-boundary-debt-waiter", daemon=True)
    thread.start()
    return thread


__all__ = ["BY_ADMISSION", "BY_BOUNDARY", "BY_WAITER", "HOLDER_KIND", "Receipts", "at_boundary", "drain", "outstanding", "record",
           "start_waiter", "wait_and_drain"]
