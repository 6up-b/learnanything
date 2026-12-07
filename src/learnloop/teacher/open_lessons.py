"""Teacher v2 TE8a: a lesson left open leaves a partial record at each session's end (spec_teacher_v2 §8.3 D, §7.2
step 1; docs/reviews/teacher-te8a.md).

Nothing closes a lesson on a timer. What changes from the open-lessons tag (``algorithm_versions.open_lessons_on``) is
that a lesson opened at the tag and left open is not invisible until it closes. **One writer, at a real boundary, never
from a read:** a partial receipt (``lesson_partial_receipts``, migration 282) is written only by an explicit desktop
operation at a session boundary, never by a request that reads (Today's open lessons, the lesson screen's intervals)
and never by the step that advances the lesson:

* **The desktop app session that holds the lesson ends** (:func:`ended_with_session`: the desktop's ``end_session``,
  and a desktop ``start_session`` that ends the sessions before it): the session ended at the app session's end, for
  every open lesson whose last journalled activity (its last turn, or the lesson screen's last foreground interval)
  falls inside that app session.
* **The desktop opens the vault** (start-up, or a switch back to it) (:func:`ended_at_open`): no lesson screen of this
  process is active then, so a lesson whose holding app session has a recorded end (ended, or adopted away from the
  desktop, which the phone records and only the desktop may act on) ended at that instant; otherwise one whose last
  activity falls on an earlier local day than now ended at that activity. A lesson whose holding app session is still
  open on the record (a crash on the same day) waits: nothing ends a session the record does not end.
* **Leaving the lesson screen for another place is no boundary** (the learner may come straight back), and an active
  lesson is never ended whatever the calendar says: a step after midnight inside one sitting writes nothing.

Each write is its own short transaction (``teacher.service.write_partial_receipt``), and only when a node landed since
the lesson's previous partial receipt. Its ``seq`` is the lesson's last turn at the end, so two writers of one end write
one row. It records the nodes landed in that session and commits their delayed retention checks then, as the close
commits them, dated from the session's end; the lesson's one transfer check stays its close's. A later partial receipt
and the close commit only the nodes landed since and re-list the partial receipts' checks
(``db.stores.lessons.FROM_PARTIAL``); every reader takes each from its partial receipt once. AD reads the partial
receipt's nodes (``adaptive_difficulty.lessons``): one opportunity per node, from the first receipt that names it.

**Authority is checked at the writer** (:func:`may_write`): the desktop's origin only (never a phone or other remote
request, which run on their own writable repositories), never on a read-only repository, never inside another
transaction (a rebuild's or a replay's included), and only at the tag. A failed write never fails the operation that
asked for it: it is logged by the lesson's id and the failure's kind, and the next boundary tries again (the writer
fence's refusal is not caught: it is a ``BaseException`` and ends the request, as every fenced write does).

A lesson opened below the tag keeps its predecessor's record whatever the vault's tag is now: its first record is its
close, as before.
"""

from __future__ import annotations

import logging
from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass
from typing import Any

from learnloop.clock import Clock, parse_utc

LOG = logging.getLogger(__name__)

#: The partial receipt's shape (a changed shape is a new version).
PARTIAL_RECEIPT_VERSION = "lesson_partial_receipt_v1"
#: How a session's end was read.
APP_SESSION_ENDED = "app_session_ended"
APP_SESSION_ADOPTED = "app_session_adopted_away"
LOCAL_DAY_ENDED = "local_day_ended"
#: The one origin that may write a partial receipt: the desktop sidecar (its request origin is None).
DESKTOP = "desktop"

#: A rule: when the lesson's session ended, by the instant given, or None.
EndRule = Callable[[Any, str, str], "SessionEnd | None"]


@dataclass(frozen=True)
class SessionEnd:
    """A lesson's session that ended: the lesson's last turn in it (``seq``), when it ended and how."""

    seq: int
    ended_at: str
    how: str
    last_activity: str
    app_session_id: str | None = None

    def as_dict(self) -> dict[str, Any]:
        return {"ended_at": self.ended_at, "how": self.how, "last_activity": self.last_activity,
                **({"app_session_id": self.app_session_id} if self.app_session_id else {})}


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


def last_activity(connection: Any, lesson_id: str) -> tuple[int, str] | None:
    """The lesson's last turn's ``seq`` and its last journalled activity: that turn, or the lesson screen's last
    interval in the foreground when it ended later (the learner still on the lesson after their last action)."""

    row = connection.execute("SELECT seq, created_at FROM lesson_turns WHERE lesson_id = ? ORDER BY seq DESC LIMIT 1",
                             (lesson_id,)).fetchone()
    if row is None:
        return None
    last = _stamp(row[1])
    if _table(connection, "lesson_activity_intervals"):
        # The screen's own clock writes these stamps (any ISO form): each is read as an instant.
        for (ended,) in connection.execute(
                "SELECT ended_at FROM lesson_activity_intervals WHERE lesson_id = ? AND foreground = 1",
                (lesson_id,)).fetchall():
            stamp = _stamp(ended)
            if stamp is not None and (last is None or stamp > last):
                last = stamp
    return (int(row[0]), last) if last is not None else None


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


def ended_with_session(session_id: str, ended_at: str) -> EndRule:
    """The rule for a desktop app session that just ended: a lesson whose last activity falls inside it ended at its
    end."""

    def rule(connection: Any, lesson_id: str, now: str) -> SessionEnd | None:
        found = last_activity(connection, lesson_id)
        row = connection.execute("SELECT started_at FROM sessions WHERE id = ?", (session_id,)).fetchone()
        if found is None or row is None or not ended_at or str(ended_at) > now:
            return None
        seq, last = found
        if not (str(row[0]) <= last <= str(ended_at)):
            return None
        return SessionEnd(seq=seq, ended_at=str(ended_at), how=APP_SESSION_ENDED, last_activity=last,
                          app_session_id=str(session_id))

    return rule


def _holding_session(connection: Any, at: str, now: str) -> tuple[str, str | None, str | None] | None:
    """The desktop app session holding ``at``: ``(id, its end, how)``, its end being its ``ended_at`` or its adoption
    away from the desktop by ``now``, whichever came first (None: still open on the record)."""

    adopted_sql = ("SELECT at FROM session_handoffs WHERE session_id = ? AND kind = 'adopt' AND from_device_id IS NULL "
                   "AND at >= ? AND at <= ? ORDER BY at LIMIT 1")
    has_handoffs = _table(connection, "session_handoffs")
    row = connection.execute(
        "SELECT id, ended_at FROM sessions WHERE started_at <= ? AND (ended_at IS NULL OR ended_at >= ?) "
        "ORDER BY started_at DESC, id DESC LIMIT 1", (at, at)).fetchone()
    if row is None:
        return None
    session_id, ended = str(row[0]), row[1]
    adopted = connection.execute(adopted_sql, (session_id, at, now)).fetchone() if has_handoffs else None
    ends = []
    if ended and str(ended) <= now:
        ends.append((str(ended), APP_SESSION_ENDED))
    if adopted is not None:
        ends.append((str(adopted[0]), APP_SESSION_ADOPTED))
    if not ends:
        return session_id, None, None
    when, how = min(ends)
    return session_id, when, how


def ended_at_open(connection: Any, lesson_id: str, now: str) -> SessionEnd | None:
    """The rule when the desktop opens the vault (module docstring)."""

    found = last_activity(connection, lesson_id)
    if found is None:
        return None
    seq, last = found
    holding = _holding_session(connection, last, now)
    if holding is not None:
        session_id, when, how = holding
        if when is None:
            return None  # still open on the record: nothing ends it but the record
        return SessionEnd(seq=seq, ended_at=when, how=str(how), last_activity=last, app_session_id=session_id)
    today, then = _local_date(now), _local_date(last)
    if today is not None and then is not None and then < today:
        return SessionEnd(seq=seq, ended_at=last, how=LOCAL_DAY_ENDED, last_activity=last)
    return None


def write_at_boundary(vault: Any, repository: Any, *, origin: str | None, rule: EndRule,
                      writer: Callable[..., bool], clock: Clock | None = None,
                      lesson_ids: Iterable[str] | None = None) -> list[str]:
    """Write, by ``writer(vault, repository, lesson_id, rule=..., origin=..., clock=...)``
    (``teacher.service.write_partial_receipt``), the partial receipt of every open lesson (or of ``lesson_ids``) whose
    session ``rule`` says ended and that landed a node since its last one; returns the lessons written. Never fails its
    caller; writes nothing without :func:`may_write`'s authority."""

    if not may_write(vault, repository, origin):
        return []
    try:
        with repository.connection() as connection:
            wanted = None if lesson_ids is None else {str(lesson_id) for lesson_id in lesson_ids}
            open_ids = [str(row[0]) for row in connection.execute(
                "SELECT id FROM lessons WHERE closed_at IS NULL ORDER BY opened_at, id").fetchall()
                if wanted is None or str(row[0]) in wanted]
    except Exception as failure:  # noqa: BLE001 - the boundary's own operation never fails on this
        LOG.warning("open lessons not read for partial receipts: %s", type(failure).__name__)
        return []
    written: list[str] = []
    for lesson_id in open_ids:
        try:
            if writer(vault, repository, lesson_id, rule=rule, origin=origin, clock=clock):
                written.append(lesson_id)
        except Exception as failure:  # noqa: BLE001 - retried at the next boundary; the fence's refusal is not caught
            LOG.warning("lesson %s partial receipt not written: %s", lesson_id, type(failure).__name__)
    return written


__all__ = [
    "APP_SESSION_ADOPTED", "APP_SESSION_ENDED", "DESKTOP", "LOCAL_DAY_ENDED", "PARTIAL_RECEIPT_VERSION", "SessionEnd",
    "ended_at_open", "ended_with_session", "last_activity", "lesson_on", "may_write", "write_at_boundary",
]
