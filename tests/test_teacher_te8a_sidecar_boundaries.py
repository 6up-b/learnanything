"""Teacher v2 TE8a: the desktop's four boundaries write open lessons' partial receipts after the operation's response is
built, in their own failure boundary (``learnloop_sidecar.lesson_boundaries``).

One test per hook: the writer fence refuses the maintenance (the vault was upgraded while this process had it open),
and the operation still returns its completed response. Then the hooks writing for real, and a phone's request writing
nothing. Every model is a fake; no network.
"""

from __future__ import annotations

import pytest

import learnloop_sidecar.handlers  # noqa: F401 -- populate METHOD_REGISTRY
from learnloop.db import writer_fence
from learnloop.teacher import open_lessons as OL
from learnloop.teacher import service as S
from learnloop_sidecar.context import SidecarContext
from learnloop_sidecar.registry import METHOD_REGISTRY
from tests.teacher_fakes import landed_turn
from tests.teacher_te8a_helpers import open_lesson, partials


def _call(ctx: SidecarContext, name: str, params: dict):
    spec = METHOD_REGISTRY[name]
    return spec.handler(ctx, spec.params_model.model_validate(params))


@pytest.fixture
def lesson(tmp_path, monkeypatch):
    lesson = open_lesson(tmp_path, monkeypatch)
    lesson.act("reply", {"text": "Yes, go on."}, turns=[landed_turn("n1")])
    return lesson


@pytest.fixture
def refused(monkeypatch):
    """Every boundary's maintenance meets the writer fence; the boundaries it reached, in order."""

    seen: list[tuple[str, str | None]] = []

    def refuse(vault, repository, *, boundary, origin, clock=None, spawn=None):
        seen.append((boundary, origin))
        raise writer_fence.WriterFenceRefusal("upgraded while open")

    monkeypatch.setattr(S, "partial_receipts_at", refuse)
    return seen


def _loaded(lesson) -> SidecarContext:
    ctx = SidecarContext()
    ctx.load(lesson.paths.root)
    return ctx


def test_opening_the_vault_completes_when_its_boundary_meets_the_fence(lesson, refused):
    ctx = _loaded(lesson)
    assert ctx.vault is not None and ctx.repository is not None
    assert refused == [(OL.AT_OPEN, OL.DESKTOP)]


def test_start_session_returns_its_session_when_its_boundary_meets_the_fence(lesson, refused):
    ctx = _loaded(lesson)
    snapshot = _call(ctx, "start_session", {})
    assert snapshot["sessionId"] and refused[-1] == (OL.AT_SESSION_START, OL.DESKTOP)
    assert lesson.rows("SELECT ended_at FROM sessions WHERE id = ?", (snapshot["sessionId"],)) == [(None,)]


def test_end_session_returns_its_summary_when_its_boundary_meets_the_fence(lesson, refused):
    ctx = _loaded(lesson)
    session_id = _call(ctx, "start_session", {})["sessionId"]
    summary = _call(ctx, "end_session", {"session_id": session_id})
    assert summary["sessionId"] == session_id and summary["endedAt"]
    assert refused[-1] == (OL.AT_SESSION_END, OL.DESKTOP)


def test_the_days_first_plan_returns_its_plan_when_its_boundary_meets_the_fence(lesson, refused):
    ctx = _loaded(lesson)
    plan = _call(ctx, "get_daily_plan", {})
    assert plan["enabled"] is True and plan["plan"]
    assert refused[-1] == (OL.AT_NEW_DAY, OL.DESKTOP)
    _call(ctx, "get_daily_plan", {})
    assert [kind for kind, _origin in refused].count(OL.AT_NEW_DAY) == 1  # the day's first build only


def test_the_hooks_write_for_real_and_a_phones_request_writes_nothing(lesson):
    from learnloop_sidecar.lesson_boundaries import at_boundary
    from learnloop_sidecar.request_origin import RequestOrigin

    ctx = _loaded(lesson)  # the open's boundary writes n1's receipt
    assert [[n["id"] for n in p["receipt"]["nodes"]] for p in partials(lesson)] == [["n1"]]
    lesson.act("reply", {"text": "Go on."}, turns=[landed_turn("n2")])
    ctx.request_origin = RequestOrigin(device_id="dev_phone")
    at_boundary(ctx, ctx.vault, ctx.repository, OL.AT_SESSION_END)
    assert len(partials(lesson)) == 1
    ctx.request_origin = None
    session_id = _call(ctx, "start_session", {})["sessionId"]
    assert [[n["id"] for n in p["receipt"]["nodes"]] for p in partials(lesson)] == [["n1"], ["n2"]]
    _call(ctx, "end_session", {"session_id": session_id})
    assert len(partials(lesson)) == 2  # nothing landed since
