"""Shared by the teacher v2 TE8a tests (open lessons): a lesson on ``lo_eigen`` with the vault-or-generated draw pinned,
the desktop's boundaries, and readers of what a lesson committed."""

from __future__ import annotations

import json
from typing import Any

from learnloop.algorithm_versions import OPEN_LESSONS_ALGORITHM_VERSION, SUCCESSOR_CHAIN
from learnloop.db.stores import lessons as store
from learnloop.teacher import open_lessons as OL
from learnloop.teacher import service as S

from tests.teacher_fakes import plan_turn
from tests.teacher_te6_helpers import DelayedLesson, force_arm

#: The tag before open lessons.
BEFORE = SUCCESSOR_CHAIN[SUCCESSOR_CHAIN.index(OPEN_LESSONS_ALGORITHM_VERSION) - 1]


def open_lesson(tmp_path: Any, monkeypatch: Any, *, arm: str = "vault", version: str | None = None) -> DelayedLesson:
    force_arm(monkeypatch, arm)
    kwargs = {"version": version} if version else {}
    return DelayedLesson(tmp_path, [plan_turn], **kwargs)


def at_open(lesson: DelayedLesson, *, clock: Any = None, origin: str | None = OL.DESKTOP) -> list[str]:
    """The desktop opening the vault: the boundary that writes the partial receipts of lessons whose session ended."""

    return S.partial_receipts_at_open(lesson.vault(), lesson.repository, origin=origin, clock=clock or lesson.clock())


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
