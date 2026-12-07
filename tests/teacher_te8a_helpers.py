"""Shared by the teacher v2 TE8a tests (open lessons): a lesson on ``lo_eigen`` with the vault-or-generated draw pinned,
the desktop's boundaries, the serving build on a check's date, and readers of what a lesson committed."""

from __future__ import annotations

import json
from datetime import datetime, timedelta
from types import SimpleNamespace
from typing import Any

from learnloop.algorithm_versions import OPEN_LESSONS_ALGORITHM_VERSION, SUCCESSOR_CHAIN
from learnloop.clock import FrozenClock
from learnloop.db.stores import lessons as store
from learnloop.followup_run.jobs import process_next_job
from learnloop.teacher import open_lessons as OL
from learnloop.teacher import service as S

from tests.teacher_fakes import plan_turn
from tests.teacher_te6_helpers import DelayedLesson, force_arm, serve_today

#: The tag before open lessons.
BEFORE = SUCCESSOR_CHAIN[SUCCESSOR_CHAIN.index(OPEN_LESSONS_ALGORITHM_VERSION) - 1]


def open_lesson(tmp_path: Any, monkeypatch: Any, *, arm: str = "vault", version: str | None = None) -> DelayedLesson:
    force_arm(monkeypatch, arm)
    kwargs = {"version": version} if version else {}
    return DelayedLesson(tmp_path, [plan_turn], **kwargs)


def boundary(lesson: DelayedLesson, kind: str = OL.AT_OPEN, *, clock: Any = None,
             origin: str | None = OL.DESKTOP) -> list[str]:
    """A desktop boundary (the vault opened, by default): the partial receipts of the open lessons that landed a node."""

    return S.partial_receipts_at(lesson.vault(), lesson.repository, boundary=kind, origin=origin,
                                 clock=clock or lesson.clock())


def partials(lesson: DelayedLesson) -> list[dict]:
    with lesson.repository.connection() as connection:
        return store.partial_receipts(connection, lesson.lesson_id)


def final_receipt(lesson: DelayedLesson) -> dict:
    with lesson.repository.connection() as connection:
        return store.receipt(connection, lesson.lesson_id)


def commitments(lesson: DelayedLesson) -> list[tuple[str, str]]:
    """Each lesson check commitment (every version): ``("lesson:<id>:<purpose>:<node>", its target item)``."""

    rows = lesson.rows("SELECT v.provenance_json, t.target_ref FROM commitments c "
                       "JOIN commitment_versions v ON v.commitment_id = c.id "
                       "JOIN commitment_target_versions t ON t.commitment_version_id = v.id "
                       "WHERE c.created_action = 'test_me_later' ORDER BY c.created_at, c.id")
    out = []
    for raw, target in rows:
        provenance = json.loads(raw or "{}")
        out.append((f"lesson:{provenance.get('lesson_id')}:{provenance.get('purpose')}:"
                    f"{provenance.get('node_id') or 'lesson'}", str(target)))
    return out


def next_day(lesson: DelayedLesson, days: int = 1) -> None:
    lesson.days += days


def partial_due(lesson: DelayedLesson, node: str = "n1") -> str:
    """The date a partial receipt gave the node's retention check."""

    return next(entry["due"] for partial in partials(lesson) for entry in partial["receipt"]["delayed_checks"]
                if entry.get("purpose") == "retention" and entry.get("node_id") == node)


def on_its_date(lesson: DelayedLesson, node: str = "n1", *, hours: int = 0) -> FrozenClock:
    """Noon (and ``hours`` more) on the date a partial receipt gave the node's check."""

    day = datetime.fromisoformat(f"{partial_due(lesson, node)}T12:00:00+00:00")
    return FrozenClock(day + timedelta(hours=hours))


def serve_on_its_date(lesson: DelayedLesson, node: str = "n1", *, hours: int = 0) -> list[Any]:
    """Today's serving build on the check's date (it asks the job to screen a written, unscreened check)."""

    return serve_today(lesson, on_its_date(lesson, node, hours=hours))


def jobs_on_its_date(lesson: DelayedLesson, node: str = "n1", *, hours: int = 0) -> list[Any]:
    """The worker's runs on the check's date (the screen at serve runs only from then)."""

    clock = on_its_date(lesson, node, hours=hours)
    outcomes = []
    while (outcome := process_next_job(lesson.vault(), lesson.repository, owner="test",
                                       clients=SimpleNamespace(author=lesson.delayed_author), clock=clock)):
        outcomes.append(outcome)
    return outcomes
