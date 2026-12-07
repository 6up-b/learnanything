"""Teacher v2 TE8a: a lesson left open leaves a partial record at each session's end (spec_teacher_v2 §8.3 D, §7.2
step 1; docs/reviews/teacher-te8a.md).

Nothing closes a lesson on a timer. What changes from the open-lessons tag (``algorithm_versions.open_lessons_on``) is
that a lesson opened at the tag and left open is not invisible until it closes. **One writer, at a real desktop
boundary, never from a read:** a partial receipt (``lesson_partial_receipts``, migration 282) is written only by an
explicit desktop operation, never by a request that reads (Today's open lessons, the lesson screen's intervals), never by
a phone or other remote request, and never by the step that advances the lesson.

**Which app session holds a lesson.** Each lesson turn records the desktop app session open when it was written
(``refs.app_session``, :func:`holding_session_id`; a lesson turn written with no desktop session open records none). A
lesson's holding session is the one its latest turn names; its end instant is the lesson's own last activity (its last
turn, or the lesson screen's last foreground interval), never the session row's last practice checkpoint.

**When a lesson's sitting ended** (:func:`sitting_ended`), read at three kinds of boundary, all for every open lesson:

* **A desktop app session ends** (``end_session``, and ``start_session`` for the sessions it ends;
  :data:`AT_SESSION_END`): a lesson whose holding session has a recorded end (ended, or adopted away from the desktop)
  ended at its last activity. That also sweeps sessions the phone ended or adopted since the last desktop boundary. A
  lesson the boundary is told is being continued (the lesson the desktop carries into the session that is starting) is
  never receipted by it: an explicit check, not a timestamp.
* **The desktop opens the vault** (start-up, or a switch back to it; :data:`AT_OPEN`): as above; and a holding session
  with no recorded end that is not this process's live session is a crash leftover: the lesson's sitting ended at its
  last activity. A lesson with no holding session ended at its last activity when that falls on an earlier local day.
* **The desktop's first plan build of a new local day** (``get_daily_plan`` building today's plan; the desktop left
  running; :data:`AT_NEW_DAY`): as at a session end; and a lesson whose last activity falls on an earlier local day
  and that has no activity today ended at that activity, whether or not its holding session is still open.

Leaving the lesson screen for another place is no boundary (the learner may come straight back), and a step after
midnight inside one sitting writes nothing (``lesson.turn`` never writes one).

Each write is its own short transaction (``teacher.service.write_partial_receipt``), and only when a node landed since
the lesson's previous partial receipt. Its ``seq`` is the lesson's last turn at the end, so two writers of one end write
one row. It records the nodes landed in that sitting and commits their delayed retention checks then, as the close
commits them, dated from the sitting's end; the lesson's one transfer check stays its close's. A later partial receipt
and the close commit only the nodes landed since and re-list the partial receipts' checks
(``db.stores.lessons.FROM_PARTIAL``); every reader takes each from its partial receipt once. AD reads the partial
receipt's nodes (``adaptive_difficulty.lessons``): one opportunity per node, from the first receipt that names it.

**Authority is checked at the writer** (:func:`may_write`): the desktop's origin only, never on a read-only repository,
never inside another transaction (a rebuild's or a replay's included), and only at the tag. A failed write never fails
the operation that asked for it: it is logged by the lesson's id and the failure's kind, and the next boundary tries
again (the writer fence's refusal is not caught: it is a ``BaseException`` and ends the request, as every fenced write
does).

A lesson opened below the tag keeps its predecessor's record whatever the vault's tag is now: its first record is its
close, as before.
"""

from __future__ import annotations

import json
import logging
from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass, field
from typing import Any

from learnloop.clock import Clock, parse_utc

LOG = logging.getLogger(__name__)

#: The partial receipt's shape (a changed shape is a new version).
PARTIAL_RECEIPT_VERSION = "lesson_partial_receipt_v1"
#: How a sitting's end was read.
APP_SESSION_ENDED = "app_session_ended"
APP_SESSION_ADOPTED = "app_session_adopted_away"
APP_SESSION_ABANDONED = "app_session_abandoned"
LOCAL_DAY_ENDED = "local_day_ended"
#: The one origin that may write a partial receipt: the desktop sidecar (its request origin is None).
DESKTOP = "desktop"
#: A lesson turn's record of the desktop app session it was written in.
APP_SESSION_REF = "app_session"
#: The three kinds of boundary.
AT_SESSION_END = "session_end"
AT_OPEN = "open"
AT_NEW_DAY = "new_day"


@dataclass(frozen=True)
class SessionEnd:
    """A lesson's sitting that ended: the lesson's last turn in it (``seq``), when it ended and how."""

    seq: int
    ended_at: str
    how: str
    last_activity: str
    app_session_id: str | None = None

    def as_dict(self) -> dict[str, Any]:
        return {"ended_at": self.ended_at, "how": self.how, "last_activity": self.last_activity,
                **({"app_session_id": self.app_session_id} if self.app_session_id else {})}


@dataclass(frozen=True)
class Boundary:
    """One desktop boundary: its kind, the lessons it is told are being continued, and this process's live app session
    (at a vault open: the session this process itself started, if any)."""

    kind: str
    continuing: frozenset[str] = field(default_factory=frozenset)
    live_session_id: str | None = None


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


def _table(connection: Any, name: str) -> bool:
    return connection.execute("SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = ?",
                              (name,)).fetchone() is not None


def holding_session_id(connection: Any) -> str | None:
    """The desktop app session open now (a lesson turn written now belongs to it), or None."""

    row = connection.execute("SELECT id FROM sessions WHERE ended_at IS NULL AND owner_device_id IS NULL "
                             "ORDER BY started_at DESC, id DESC LIMIT 1").fetchone()
    return str(row[0]) if row is not None else None


@dataclass(frozen=True)
class Activity:
    """A lesson's activity as the journal records it: its last turn, its last activity, its holding app session."""

    seq: int
    last: str
    holding_session_id: str | None


def last_activity(connection: Any, lesson_id: str) -> Activity | None:
    """The lesson's last turn's ``seq``, its last journalled activity (that turn, or the lesson screen's last foreground
    interval when it ended later) and the app session its latest turn names."""

    row = connection.execute("SELECT seq, created_at, refs_json FROM lesson_turns WHERE lesson_id = ? "
                             "ORDER BY seq DESC LIMIT 1", (lesson_id,)).fetchone()
    if row is None:
        return None
    last = _stamp(row[1])
    try:
        holding = (json.loads(row[2] or "{}") or {}).get(APP_SESSION_REF)
    except ValueError:
        holding = None
    if _table(connection, "lesson_activity_intervals"):
        # The screen's own clock writes these stamps (any ISO form): each is read as an instant.
        for (ended,) in connection.execute(
                "SELECT ended_at FROM lesson_activity_intervals WHERE lesson_id = ? AND foreground = 1",
                (lesson_id,)).fetchall():
            stamp = _stamp(ended)
            if stamp is not None and (last is None or stamp > last):
                last = stamp
    if last is None:
        return None
    return Activity(seq=int(row[0]), last=last, holding_session_id=str(holding) if holding else None)


def _stamp(value: Any) -> str | None:
    """An instant in the ledger's own form (``clock.utc_now_iso``'s), so stamps compare as text in SQL too."""

    try:
        when = parse_utc(str(value)) if value else None
    except ValueError:
        return None
    return None if when is None else when.replace(microsecond=0).isoformat().replace("+00:00", "Z")


def _local_date(at: str) -> Any:
    when = parse_utc(at)
    return None if when is None else when.astimezone().date()


def _session_end(connection: Any, session_id: str, now: str) -> tuple[str, str] | None:
    """The recorded end of an app session by ``now``: ``(when, how)``, its ``ended_at`` or its adoption away from the
    desktop, whichever came first; None while it is open on the record."""

    row = connection.execute("SELECT ended_at FROM sessions WHERE id = ?", (session_id,)).fetchone()
    ends = []
    if row is not None and row[0] and str(row[0]) <= now:
        ends.append((str(row[0]), APP_SESSION_ENDED))
    if _table(connection, "session_handoffs"):
        adopted = connection.execute(
            "SELECT at FROM session_handoffs WHERE session_id = ? AND kind = 'adopt' AND from_device_id IS NULL "
            "AND at <= ? ORDER BY at LIMIT 1", (session_id, now)).fetchone()
        if adopted is not None:
            ends.append((str(adopted[0]), APP_SESSION_ADOPTED))
    return min(ends) if ends else None


def sitting_ended(connection: Any, lesson_id: str, now: str, boundary: Boundary) -> SessionEnd | None:
    """When the lesson's sitting ended, read at ``boundary`` (module docstring), or None (it may still be going on)."""

    if lesson_id in boundary.continuing:
        return None
    found = last_activity(connection, lesson_id)
    if found is None:
        return None
    holding = found.holding_session_id
    today, then = _local_date(now), _local_date(found.last)
    earlier_day = today is not None and then is not None and then < today
    if holding is not None:
        ended = _session_end(connection, holding, now)
        if ended is not None:
            return SessionEnd(seq=found.seq, ended_at=found.last, how=ended[1], last_activity=found.last,
                              app_session_id=holding)
        if boundary.kind == AT_OPEN and holding != boundary.live_session_id:
            return SessionEnd(seq=found.seq, ended_at=found.last, how=APP_SESSION_ABANDONED, last_activity=found.last,
                              app_session_id=holding)
        if boundary.kind == AT_NEW_DAY and earlier_day:
            return SessionEnd(seq=found.seq, ended_at=found.last, how=LOCAL_DAY_ENDED, last_activity=found.last,
                              app_session_id=holding)
        return None
    if boundary.kind in (AT_OPEN, AT_NEW_DAY) and earlier_day:
        return SessionEnd(seq=found.seq, ended_at=found.last, how=LOCAL_DAY_ENDED, last_activity=found.last)
    return None


def write_at_boundary(vault: Any, repository: Any, *, origin: str | None, boundary: Boundary,
                      writer: Callable[..., bool], clock: Clock | None = None,
                      lesson_ids: Iterable[str] | None = None) -> list[str]:
    """Write, by ``writer(vault, repository, lesson_id, boundary=..., origin=..., clock=...)``
    (``teacher.service.write_partial_receipt``), the partial receipt of every open lesson opened at the tag (or of
    ``lesson_ids``) whose sitting ``boundary`` says ended and that landed a node since its last one; returns the lessons
    written. Never fails its caller; writes nothing without :func:`may_write`'s authority."""

    if not may_write(vault, repository, origin):
        return []
    try:
        with repository.connection() as connection:
            wanted = None if lesson_ids is None else {str(lesson_id) for lesson_id in lesson_ids}
            open_ids = [str(row[0]) for row in connection.execute(
                "SELECT id, algorithm_version FROM lessons WHERE closed_at IS NULL ORDER BY opened_at, id").fetchall()
                if (wanted is None or str(row[0]) in wanted) and lesson_on({"algorithm_version": row[1]})]
    except Exception as failure:  # noqa: BLE001 - the boundary's own operation never fails on this
        LOG.warning("open lessons not read for partial receipts: %s", type(failure).__name__)
        return []
    written: list[str] = []
    for lesson_id in open_ids:
        try:
            if writer(vault, repository, lesson_id, boundary=boundary, origin=origin, clock=clock):
                written.append(lesson_id)
        except Exception as failure:  # noqa: BLE001 - retried at the next boundary; the fence's refusal is not caught
            LOG.warning("lesson %s partial receipt not written: %s", lesson_id, type(failure).__name__)
    return written


__all__ = [
    "APP_SESSION_ABANDONED", "APP_SESSION_ADOPTED", "APP_SESSION_ENDED", "APP_SESSION_REF", "AT_NEW_DAY", "AT_OPEN",
    "AT_SESSION_END", "Activity", "Boundary", "DESKTOP", "LOCAL_DAY_ENDED", "PARTIAL_RECEIPT_VERSION", "SessionEnd",
    "holding_session_id", "last_activity", "lesson_on", "may_write", "sitting_ended", "write_at_boundary",
]
