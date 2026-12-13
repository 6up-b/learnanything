"""Whether the learner has had a lesson's reply in front of them: the "opened through" read.

A lesson reply can be committed while the learner is not looking at the lesson (a step finishing in the background),
and it counts as exposure from the moment it is committed. To say honestly that an answer counted as practice because
of a reply the learner had not had on screen, or that a lesson has a new reply, one read answers when a lesson was last
in front of the learner: the latest moment, up to an instant, at which the desktop lesson screen was in the foreground
with input, from the intervals that screen records (``lesson_activity_intervals``).

* Only foreground intervals count: the column's 0 means idle or hidden, and it cannot say which.
* Stamps are compared as instants, never as text: the intervals keep milliseconds (``…:05.300Z``) and the ledger's own
  stamps are whole seconds (``…:05Z``), which do not sort together as text. A display stamped in a whole second is read
  as the start of that second, so an interval that ended anywhere in that second counts as opened although the display
  may have committed later in it: the read errs toward "opened". For the same reason a whole-second instant asked about
  covers its whole second (up to, not including, the next); a stamp with a fraction is that exact instant.
* Only the desktop lesson screen records intervals, and only for a lesson whose capabilities include ``episodes``. Any
  other lesson is **not judged**: nothing can be known about it, and every reader says so rather than guessing.

It shows that the screen was in front of the learner after the reply was saved, not that the reply was read: a reply
left on screen unread counts as opened, and one read only in a finished lesson's review, on a device whose intervals
never reach this database, or just before the app closed with its last interval unsent counts as not opened.

It sits with the database's other derived reads because the attempt's door reads it (to record what primed an
answer) as well as the teacher and the sidecar: it imports nothing above the lesson store and the clock, so every one of
them can read it without a cycle.
"""

from __future__ import annotations

import sqlite3
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Any

from learnloop.clock import parse_utc
from learnloop.db.stores import lessons as store

#: The turns the lesson screen shows as output that the learner did not write. An accepted teacher turn is one too,
#: but only accepted (a rejected one is never shown), so it is decided by :func:`is_display`, not by this set alone.
DISPLAY_ACTIONS = frozenset({
    "pose_prediction", "pose_check", "check_result", "check_withdrawn", "topic_offer", "topic_refused", "visual",
    "close", "goal_lo", "probe_served", "probe_result", "probe_refused",
})
TEACHER_TURN = "teacher_turn"
#: A reveal row's basis for a lesson's display: ``lesson:<lesson id>``.
LESSON_BASIS_PREFIX = "lesson:"

_SECOND = timedelta(seconds=1)


def is_display(turn: Mapping[str, Any]) -> bool:
    """Whether a lesson turn is output the screen shows the learner (an accepted teacher turn, or a display action)."""

    action = str(turn.get("action") or "")
    if action == TEACHER_TURN:
        return turn.get("validation") == "ok"
    return action in DISPLAY_ACTIONS


def lesson_capabilities(lesson: Mapping[str, Any], turns: Sequence[Mapping[str, Any]]) -> frozenset[str]:
    """The lesson's tools: the capabilities saved on it, or for an older lesson the accepted teacher turn's flags (an
    interrupted open has only its brief version as evidence of the questions it may ask). The teacher's contracts call
    this, so the lesson screen, the interval writer and this read agree on which lessons record intervals."""

    saved = (lesson.get("goal") or {}).get("capabilities")
    if saved is not None:
        return frozenset(str(value) for value in saved)
    last = next((t.get("payload") or {} for t in reversed(turns)
                 if t["action"] == TEACHER_TURN and t["validation"] == "ok"), {})
    enabled = set()
    if last.get("visuals"):
        enabled.add("visuals")
    if last.get("episodes"):
        enabled.add("episodes")
    if lesson.get("brief_version") == "lesson_brief_v2":
        enabled.add("probes")
    return frozenset(enabled)


def lesson_of(basis: Any) -> str | None:
    """The lesson a reveal row's basis names, or None when it is not a lesson's display."""

    text = basis if isinstance(basis, str) else ""
    return text[len(LESSON_BASIS_PREFIX):] or None if text.startswith(LESSON_BASIS_PREFIX) else None


# -- the pure definition ----------------------------------------------------------------------------------------------


def instant(stamp: Any) -> datetime | None:
    """A stored stamp (any ISO form, either precision) as an instant, or None when it cannot be read."""

    if not stamp:
        return None
    try:
        return parse_utc(str(stamp))
    except (TypeError, ValueError):
        return None


def _display_moment(stamp: Any) -> datetime | None:
    moment = instant(stamp)
    return None if moment is None else moment.replace(microsecond=0)


@dataclass(frozen=True)
class _Asked:
    """The instant a read is asked about, with whether a stamp at ``until`` itself is inside it."""

    until: datetime
    inclusive: bool

    def covers(self, moment: datetime) -> bool:
        return moment <= self.until if self.inclusive else moment < self.until


def _asked(at: Any) -> _Asked | None:
    """A stamp written with a fraction of a second (``…:10.000Z``) is that exact instant, included. A whole-second
    stamp (``…:10Z``, the clock's truncated form) stands for any moment in its second: it covers that whole second and
    nothing of the next, so its boundary is the start of the next second, excluded. Reading the whole second errs
    toward "opened" (an interval begun within the decision's own second counts)."""

    moment = instant(at)
    if moment is None:
        return None
    text = str(at)
    precise = "." in text.split("T", 1)[-1]
    return _Asked(moment, True) if precise else _Asked(moment.replace(microsecond=0) + _SECOND, False)


def opened_through(intervals: Iterable[Mapping[str, Any]], at: Any) -> datetime | None:
    """The latest moment up to ``at`` at which the lesson screen was in the foreground with input: over the foreground
    intervals that started within ``at`` (:func:`_asked`), the latest of their ends (each cut at ``at``'s boundary);
    None when there is none. An interval whose stamps cannot be read proves nothing."""

    asked = _asked(at)
    if asked is None:
        return None
    latest: datetime | None = None
    for interval in intervals:
        if not interval.get("foreground"):
            continue
        started, ended = instant(interval.get("started_at")), instant(interval.get("ended_at"))
        if started is None or ended is None or not asked.covers(started):
            continue
        reached = min(ended, asked.until)
        if latest is None or reached > latest:
            latest = reached
    return latest


def not_opened(stamp: Any, opened: datetime | None, at: Any) -> bool:
    """Whether a display stamped ``stamp`` was saved after the lesson was last in front of the learner (``opened``,
    :func:`opened_through` at ``at``), as of ``at``. A display after ``at``, or one whose stamp cannot be read, is not
    called unopened."""

    shown, asked = _display_moment(stamp), _asked(at)
    if shown is None or asked is None or not asked.covers(shown):
        return False
    return opened is None or opened < shown


# -- the one reader ---------------------------------------------------------------------------------------------------


@dataclass(frozen=True)
class Opening:
    """One lesson as of an instant: whether its screen records intervals (``judged``), and when it was last in front of
    the learner (None: never, as far as the intervals show)."""

    judged: bool
    opened_through: datetime | None = None

    def unopened(self, stamp: Any, at: Any) -> bool:
        """Whether a display of this lesson stamped ``stamp`` is not opened as of ``at`` (never, when not judged)."""

        return self.judged and not_opened(stamp, self.opened_through, at)


NOT_JUDGED = Opening(judged=False)


def _intervals_present(connection: sqlite3.Connection) -> bool:
    return connection.execute("SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = 'lesson_activity_intervals'"
                              ).fetchone() is not None


def _judged(connection: sqlite3.Connection, lesson: Mapping[str, Any]) -> bool:
    # An older lesson's capabilities are on its accepted turns, so its turns are read only when none are saved.
    turns = () if "capabilities" in (lesson.get("goal") or {}) else store.turns(connection, str(lesson["id"]))
    return "episodes" in lesson_capabilities(lesson, turns)


def opening(connection: sqlite3.Connection, lesson_ids: Iterable[str], at: Any) -> dict[str, Opening]:
    """Each lesson's :class:`Opening` as of ``at``: its capability, then its foreground intervals folded by
    :func:`opened_through`. A lesson that does not exist, or a database without the intervals' table, is not judged."""

    wanted = sorted({str(value) for value in lesson_ids if value})
    if not wanted:
        return {}
    present = _intervals_present(connection)
    out: dict[str, Opening] = {}
    for lesson_id in wanted:
        lesson = store.lesson(connection, lesson_id)
        if lesson is None or not present or not _judged(connection, lesson):
            out[lesson_id] = NOT_JUDGED
            continue
        rows = connection.execute(
            "SELECT started_at, ended_at, foreground FROM lesson_activity_intervals WHERE lesson_id = ? "
            "AND foreground = 1", (lesson_id,)).fetchall()
        out[lesson_id] = Opening(judged=True, opened_through=opened_through(
            ({"started_at": row[0], "ended_at": row[1], "foreground": row[2]} for row in rows), at))
    return out


def new_reply(connection: sqlite3.Connection, lesson_id: str, at: Any) -> bool | None:
    """Whether the lesson's latest display was saved after the lesson was last in front of the learner, as of ``at``;
    None when the lesson is not judged. A lesson with no display has no new reply."""

    found = opening(connection, [lesson_id], at).get(str(lesson_id), NOT_JUDGED)
    if not found.judged:
        return None
    for action, validation, created_at in connection.execute(
            "SELECT action, validation, created_at FROM lesson_turns WHERE lesson_id = ? ORDER BY seq DESC",
            (str(lesson_id),)):
        if is_display({"action": action, "validation": validation}):
            return found.unopened(created_at, at)
    return False


__all__ = [
    "DISPLAY_ACTIONS", "LESSON_BASIS_PREFIX", "NOT_JUDGED", "Opening", "instant", "is_display", "lesson_capabilities",
    "lesson_of", "new_reply", "not_opened", "opened_through", "opening",
]
