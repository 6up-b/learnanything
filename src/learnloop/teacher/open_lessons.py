"""Teacher v2 TE8a: a lesson left open leaves a partial record at each desktop boundary (spec_teacher_v2 §8.3 D, §7.2
step 1; docs/reviews/teacher-te8a.md).

Nothing closes a lesson on a timer. What changes from the open-lessons tag (``algorithm_versions.open_lessons_on``) is
that a lesson opened at the tag and left open is not invisible until it closes. **One writer, at a desktop boundary,
never from a read:** a partial receipt (``lesson_partial_receipts``, migration 282) is written only at one of the
desktop's own operations, after that operation's response is built (``learnloop_sidecar.lesson_boundaries``):

* ``end_session`` and ``start_session`` (:data:`AT_SESSION_END`, :data:`AT_SESSION_START`);
* the desktop opening the vault (:data:`AT_OPEN`);
* the desktop's first ``get_daily_plan`` of a local day (:data:`AT_NEW_DAY`).

At each, every open lesson opened at the tag with a landed node no partial receipt has recorded yet gets one (no
inference of which sitting ended: a boundary receipts what landed). Never a request that reads (Today's open lessons,
the lesson screen's intervals), never a phone or other remote request, and never the step that advances the lesson
(``lesson.turn`` writes none of its own, at midnight or otherwise).

A boundary that finds a lesson step running writes nothing then and records a debt instead
(``teacher.boundary_debts``): the receipts it owed are written, with their meaning unchanged, by whichever comes first
of the step's waiter, the next step's admission (before that step writes anything) and the next boundary.

A receipt written while the learner is still in the lesson is harmless: a later receipt and the close commit only the
nodes landed since, and a check's exposure is judged by its answer when it is served
(``followup_run.lesson_delayed``), never by when the receipt was written.

Each write is its own short transaction (``teacher.service.write_partial_receipt``). Its ``seq`` is the lesson's last
turn, so two boundaries at one turn write one row; its ``session_ended_at`` is the lesson's last activity (its last
turn, or the lesson screen's last foreground interval when that ended later), from which its checks are dated. It
records the nodes landed since the lesson's previous partial receipt and commits their delayed retention checks then,
as the close commits them; the lesson's one transfer check stays its close's. A later partial receipt and the close
commit only the nodes landed since and re-list the partial receipts' checks (``db.stores.lessons.FROM_PARTIAL``);
every reader takes each from its partial receipt once. AD reads the partial receipt's nodes
(``adaptive_difficulty.lessons``): one opportunity per node, from the first receipt that names it.

**Authority is checked at the writer** (:func:`may_write`): the desktop's origin only, never on a read-only repository,
never inside another transaction (a rebuild's or a replay's included), and only at the tag. A failed write never fails
the boundary's operation: an ordinary failure is logged by the lesson's id and the failure's kind and the next boundary
tries again; the writer fence's refusal stops the boundary's writes and the completed response stands.

A lesson opened below the tag keeps its predecessor's record whatever the vault's tag is now: its first record is its
close, as before.
"""

from __future__ import annotations

import logging
from collections.abc import Callable, Mapping
from typing import Any

from learnloop.clock import Clock, parse_utc

LOG = logging.getLogger(__name__)

#: The partial receipt's shape (a changed shape is a new version).
PARTIAL_RECEIPT_VERSION = "lesson_partial_receipt_v1"
#: The one origin that may write a partial receipt: the desktop sidecar (its request origin is None).
DESKTOP = "desktop"
#: The four boundaries.
AT_SESSION_END = "session_end"
AT_SESSION_START = "session_start"
AT_OPEN = "open"
AT_NEW_DAY = "new_day"
BOUNDARIES = (AT_SESSION_END, AT_SESSION_START, AT_OPEN, AT_NEW_DAY)


def lesson_on(lesson: Mapping[str, Any] | None) -> bool:
    """Whether the lesson leaves partial receipts: opened at the open-lessons tag or later, and still open."""

    from learnloop.algorithm_versions import open_lessons_on

    return bool(lesson) and lesson.get("closed_at") is None and open_lessons_on(lesson.get("algorithm_version"))


def may_write(vault: Any, repository: Any, origin: str | None) -> bool:
    """Whether a partial receipt may be written now (module docstring): the desktop's origin, at the tag, on a writable
    repository and outside every other transaction."""

    from learnloop.algorithm_versions import open_lessons_on

    return (origin == DESKTOP and open_lessons_on(vault.config.algorithms.algorithm_version)
            and not getattr(repository, "_read_only", False) and not repository.in_atomic())


def last_activity(connection: Any, lesson_id: str) -> tuple[int, str] | None:
    """The lesson's last turn's ``seq`` and its last journalled activity (that turn, or the lesson screen's last
    foreground interval when it ended later), or None (no turn)."""

    row = connection.execute("SELECT seq, created_at FROM lesson_turns WHERE lesson_id = ? ORDER BY seq DESC LIMIT 1",
                             (lesson_id,)).fetchone()
    if row is None:
        return None
    last = _stamp(row[1])
    if connection.execute("SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = 'lesson_activity_intervals'"
                          ).fetchone() is not None:
        # The screen's own clock writes these stamps (any ISO form): each is read as an instant.
        for (ended,) in connection.execute(
                "SELECT ended_at FROM lesson_activity_intervals WHERE lesson_id = ? AND foreground = 1",
                (lesson_id,)).fetchall():
            stamp = _stamp(ended)
            if stamp is not None and (last is None or stamp > last):
                last = stamp
    return None if last is None else (int(row[0]), last)


def _stamp(value: Any) -> str | None:
    """An instant in the ledger's own form (``clock.utc_now_iso``'s), so stamps compare as text in SQL too."""

    try:
        when = parse_utc(str(value)) if value else None
    except ValueError:
        return None
    return None if when is None else when.replace(microsecond=0).isoformat().replace("+00:00", "Z")


def write_at_boundary(vault: Any, repository: Any, *, origin: str | None, boundary: str,
                      writer: Callable[..., bool], clock: Clock | None = None) -> list[str]:
    """Write, by ``writer(vault, repository, lesson_id, boundary=..., origin=..., clock=...)``
    (``teacher.service.write_partial_receipt``), the partial receipt of every open lesson opened at the tag that landed
    a node since its last one; returns the lessons written. Writes nothing without :func:`may_write`'s authority. An
    ordinary failure is logged and the next lesson is written; the writer fence's refusal is a ``BaseException`` and
    ends the boundary (its caller's failure boundary takes it)."""

    if not may_write(vault, repository, origin):
        return []
    with repository.connection() as connection:
        open_ids = [str(row[0]) for row in connection.execute(
            "SELECT id, algorithm_version FROM lessons WHERE closed_at IS NULL ORDER BY opened_at, id").fetchall()
            if lesson_on({"algorithm_version": row[1]})]
    written: list[str] = []
    for lesson_id in open_ids:
        try:
            if writer(vault, repository, lesson_id, boundary=boundary, origin=origin, clock=clock):
                written.append(lesson_id)
        except Exception as failure:  # noqa: BLE001 - retried at the next boundary; the fence's refusal is not caught
            LOG.warning("lesson %s partial receipt not written: %s", lesson_id, type(failure).__name__)
    return written


__all__ = [
    "AT_NEW_DAY", "AT_OPEN", "AT_SESSION_END", "AT_SESSION_START", "BOUNDARIES", "DESKTOP", "PARTIAL_RECEIPT_VERSION",
    "last_activity", "lesson_on", "may_write", "write_at_boundary",
]
