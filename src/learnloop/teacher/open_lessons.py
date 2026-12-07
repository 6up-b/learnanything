"""Teacher v2 TE8a: a lesson left open leaves a partial record at each session's end (spec_teacher_v2 §8.3 D, §7.2
step 1; docs/reviews/teacher-te8a.md).

Nothing closes a lesson on a timer. What changes from the open-lessons tag (``algorithm_versions.open_lessons_on``) is
that a lesson opened at the tag and left open is not invisible until it closes:

* **When a session ended** (:func:`session_end`) is read from what the journal already records, in this order: the
  lesson's last journalled activity (its last turn, or the lesson screen's last interval in the foreground) belongs
  to an app session (``sessions``) that has a recorded end, ended or adopted away to another device
  (``session_handoffs``): the session ended at that instant. Otherwise, when that activity falls on an earlier local
  day than now, the session ended at the activity. Nothing else ends one: no constant, no idle timer.
* **The partial receipt** (``lesson_partial_receipts``, migration 282) is written by the first reader that notices
  the end (:func:`notice`: a lesson's next action, Today's open-lesson line), in its own short transaction, and only
  when a node landed since the lesson's previous partial receipt. Its ``seq`` is the lesson's last turn at the end, so
  two readers noticing the same end write one row. It records the nodes landed in that session and commits their
  delayed retention checks then, as the close commits them (``teacher.delayed.commit_checks``, with TE6's draw and,
  for a generated question, its screen against what the lesson displayed by the session's end), dated from the
  session's end. The lesson's one transfer check stays its close's.
* **Never twice.** A later partial receipt and the close commit only the nodes landed since; the close re-lists the
  partial receipts' checks (``db.stores.lessons.FROM_PARTIAL``) and every reader takes each from its partial receipt
  once. AD reads the partial receipt's nodes (``adaptive_difficulty.lessons``): one opportunity per node, from the
  first receipt that names it.

A lesson opened below the tag keeps its predecessor's record whatever the vault's tag is now: its first record is its
close, as before (a partial receipt for a lesson open since before the upgrade would date checks for sessions that
ended weeks earlier).

A failed write never fails the reader: it is logged by the lesson's id and the failure's kind, and the next reader
tries again (the writer fence's refusal is not caught: it is a ``BaseException`` and ends the reader's request, as
every fenced write does). Nothing is written inside another transaction or on a read-only repository.
"""

from __future__ import annotations

import logging
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from typing import Any

from learnloop.clock import Clock, parse_utc, utc_now_iso
from learnloop.db.stores import lessons as store

LOG = logging.getLogger(__name__)

#: The partial receipt's shape (a changed shape is a new version).
PARTIAL_RECEIPT_VERSION = "lesson_partial_receipt_v1"
#: How a session's end was read (:func:`session_end`).
APP_SESSION_ENDED = "app_session_ended"
APP_SESSION_ADOPTED = "app_session_adopted_away"
LOCAL_DAY_ENDED = "local_day_ended"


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


def _app_session_end(connection: Any, at: str, now: str) -> tuple[str, str, str] | None:
    """``(ended at, how, session id)`` when the desktop app session holding ``at`` has a recorded end by ``now``: its
    ``ended_at``, or its adoption away from the desktop (the lesson screen is the desktop's). None when no session holds
    ``at`` or the one that does is still going on the desktop."""

    adopted_sql = ("SELECT at FROM session_handoffs WHERE session_id = ? AND kind = 'adopt' AND from_device_id IS NULL "
                   "AND at >= ? AND at <= ? ORDER BY at LIMIT 1")
    has_handoffs = _table(connection, "session_handoffs")
    for session_id, ended in connection.execute(
            "SELECT id, ended_at FROM sessions WHERE started_at <= ? AND (ended_at IS NULL OR ended_at >= ?) "
            "ORDER BY started_at DESC, id DESC", (at, at)).fetchall():
        adopted = connection.execute(adopted_sql, (session_id, at, now)).fetchone() if has_handoffs else None
        ends = []
        if ended and str(ended) <= now:
            ends.append((str(ended), APP_SESSION_ENDED))
        if adopted is not None:
            ends.append((str(adopted[0]), APP_SESSION_ADOPTED))
        if ends:
            when, how = min(ends)
            return when, how, str(session_id)
        return None
    return None


def _local_date(at: str) -> Any:
    when = parse_utc(at)
    return None if when is None else when.astimezone().date()


def session_end(connection: Any, lesson_id: str, *, now: str) -> SessionEnd | None:
    """The lesson's session that ended by ``now`` (module docstring), or None (it may still be going on)."""

    found = last_activity(connection, lesson_id)
    if found is None:
        return None
    seq, last = found
    app = _app_session_end(connection, last, now)
    if app is not None:
        return SessionEnd(seq=seq, ended_at=app[0], how=app[1], last_activity=last, app_session_id=app[2])
    today, then = _local_date(now), _local_date(last)
    if today is not None and then is not None and then < today:
        return SessionEnd(seq=seq, ended_at=last, how=LOCAL_DAY_ENDED, last_activity=last)
    return None


def write_partial(vault: Any, repository: Any, lesson_id: str, *, clock: Clock | None = None) -> bool:
    """The lesson's partial receipt for the session that ended, when one ended and a node landed in it since the last
    partial receipt (one short transaction: the session's end is read again under the write lock). True when it was
    written here."""

    from learnloop.algorithm_versions import open_lessons_on
    from learnloop.teacher import delayed as D
    from learnloop.teacher import delayed_generated as DG
    from learnloop.teacher import service as S
    from learnloop.vault.loader import load_vault

    if not open_lessons_on(vault.config.algorithms.algorithm_version):
        return False
    now = utc_now_iso(clock)
    with repository.atomic():
        connection = repository.connection()
        if not lesson_on(store.lesson(connection, lesson_id)):
            return False
        end = session_end(connection, lesson_id, now=now)
        if end is None:
            return False
        state = S.load_state(repository, lesson_id)
        if any(int(partial["seq"]) >= end.seq for partial in state.partials):
            return False
        rows = store.checks(connection, lesson_id)
        recorded = set(state.partial_nodes())
        landed = S.landed_nodes(state, rows)
        new = [node for node in landed if str(node["id"]) not in recorded]
        if not new:
            return False
        loaded = (load_vault(vault.root) if any(i not in vault.practice_items for i in state.minted.values())
                  else vault)
        shown = D.shown_vault_items(loaded, S.displayed_texts(state))
        lesson_items_by_lo, forecast_items = S._check_items(rows)
        entries, warnings = D.commit_checks(
            loaded, repository, lesson_id=lesson_id, landed=landed,
            goal_learning_object_ids=(state.brief.get("goal") or {}).get("learning_object_ids") or [],
            lesson_items_by_lo=lesson_items_by_lo, shown_items=[*state.minted.values(), *shown],
            taught_learning_objects=[node["lo_id"] for node in landed if node.get("lo_id")],
            forecast_items=forecast_items, draw_for=S._draw_for(loaded, repository, state), clock=clock,
            fixed=state.partial_checks(), dated_from=end.ended_at, with_transfer=False)
        screen = S._delayed_screen(state, None, shown)
        if DG.on(loaded):
            exposure = DG.exposure_of(loaded, screen["texts"], screen["minted"], screen["shown"])
            warnings = [*warnings, *DG.at_close(loaded, repository, lesson_id=lesson_id, entries=entries,
                                                exposure=exposure, clock=clock, screened_until=end.ended_at)]
        new_ids = {str(node["id"]) for node in new}
        nodes = [{"id": str(node["id"]), "lo_id": node.get("lo_id"), "status": "landed"} for node in new]
        receipt = {
            "version": PARTIAL_RECEIPT_VERSION,
            "lesson_id": lesson_id,
            "seq": end.seq,
            "session": end.as_dict(),
            "nodes": nodes,
            "nodes_summary": nodes,
            "delayed_checks": entries,
            "forecasts": sorted(key for key, data in state.forecasts.items()
                                if data.get("kind") == "lesson_step_retained" and str(data.get("node")) in new_ids),
            "exposure": S._receipt_exposure(loaded, state, S._lesson_reveals(repository, state), shown),
            "warnings": list(warnings),
            # TE6's screen inputs as of the session's end, for a generated question still being written (as the final
            # receipt keeps the whole lesson's).
            **({"delayed_screen": screen} if any(entry.get("source") == DG.GENERATED for entry in entries) else {}),
        }
        return store.insert_partial_receipt(
            connection, lesson_id=lesson_id, seq=end.seq, version=PARTIAL_RECEIPT_VERSION,
            session_ended_at=end.ended_at, receipt=receipt,
            algorithm_version=vault.config.algorithms.algorithm_version, created_at=now)


def notice(vault: Any, repository: Any, *, clock: Clock | None = None,
           lesson_ids: Iterable[str] | None = None) -> list[str]:
    """Write the partial receipt of every open lesson (or of ``lesson_ids``) whose session ended and that landed a node
    since its last one; returns the lessons written. Never fails its caller and never writes inside another
    transaction or on a read-only repository (module docstring)."""

    from learnloop.algorithm_versions import open_lessons_on

    if (not open_lessons_on(vault.config.algorithms.algorithm_version) or repository.in_atomic()
            or getattr(repository, "_read_only", False)):
        return []
    try:
        with repository.connection() as connection:
            wanted = None if lesson_ids is None else {str(lesson_id) for lesson_id in lesson_ids}
            open_ids = [str(row[0]) for row in connection.execute(
                "SELECT id FROM lessons WHERE closed_at IS NULL ORDER BY opened_at, id").fetchall()
                if wanted is None or str(row[0]) in wanted]
    except Exception as failure:  # noqa: BLE001 - a reader never fails on this
        LOG.warning("open lessons not read for partial receipts: %s", type(failure).__name__)
        return []
    written: list[str] = []
    for lesson_id in open_ids:
        try:
            if write_partial(vault, repository, lesson_id, clock=clock):
                written.append(lesson_id)
        except Exception as failure:  # noqa: BLE001 - retried by the next reader; the fence's refusal is not caught
            LOG.warning("lesson %s partial receipt not written: %s", lesson_id, type(failure).__name__)
    return written


__all__ = [
    "APP_SESSION_ADOPTED", "APP_SESSION_ENDED", "LOCAL_DAY_ENDED", "PARTIAL_RECEIPT_VERSION", "SessionEnd",
    "last_activity", "lesson_on", "notice", "session_end", "write_partial",
]
