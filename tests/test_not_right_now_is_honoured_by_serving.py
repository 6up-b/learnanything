"""A question put off with "Not right now" is not served again at once, by the plan or by Today's list.

Before, the deferral was read only by the Ignition pick: the plan's open block still held the served question, so
Continue served it again at once, and the scheduler's queue ranked it as before.
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

import pytest

import learnloop.clock as clock_module
import learnloop_sidecar.handlers  # noqa: F401 -- populate METHOD_REGISTRY
from learnloop.algorithm_versions import PROBE_ROUTER_FIXES_ALGORITHM_VERSION
from learnloop_sidecar.context import SidecarContext
from learnloop_sidecar.registry import METHOD_REGISTRY
from tests.helpers import create_daily_plan_vault
from tests.ih2_lessons_compete_helpers import QUIET
from tests.router_model_fakes import never_stop_or_offer_draws

DAY1 = datetime(2026, 10, 12, 9, 0, tzinfo=UTC)
ITEMS = {"lo_extra": [("pi_extra_1", 2.0), ("pi_extra_2", 2.0)]}


def _call(ctx: SidecarContext, name: str, params: dict):
    spec = METHOD_REGISTRY[name]
    return spec.handler(ctx, spec.params_model.model_validate(params))


def _ctx(root) -> SidecarContext:
    ctx = SidecarContext()
    ctx.load(root)
    ctx.grading_provider_override = "manual"
    return ctx


def _at(monkeypatch, moment: datetime) -> None:
    monkeypatch.setattr(clock_module.SystemClock, "now", lambda _self: moment)


def _queue_ids(ctx: SidecarContext, session_id: str) -> list[str]:
    queue = _call(ctx, "get_today_queue", {"sessionId": session_id})
    return [item["practiceItemId"] for section in queue["sections"] for item in section["items"]]


@pytest.fixture
def vault(tmp_path, monkeypatch):
    never_stop_or_offer_draws(monkeypatch)
    return create_daily_plan_vault(tmp_path / "vault", learning_objects=ITEMS, plan_toml=QUIET)


def test_continue_after_not_right_now_serves_another_question(vault, monkeypatch):
    _at(monkeypatch, DAY1)
    ctx = _ctx(vault.root)
    session_id = _call(ctx, "start_session", {"availableMinutes": 25})["sessionId"]
    first = _call(ctx, "next_plan_item", {"sessionId": session_id, "serve": True})["step"]

    _call(ctx, "practice.defer_not_now", {"practiceItemId": first["practiceItemId"], "sessionId": session_id})
    after = _call(ctx, "next_plan_item", {"sessionId": session_id, "serve": True})

    assert after["step"].get("practiceItemId") != first["practiceItemId"]


def test_todays_list_leaves_a_deferred_question_out_until_its_backoff_ends(vault, monkeypatch):
    _at(monkeypatch, DAY1)
    ctx = _ctx(vault.root)
    session_id = _call(ctx, "start_session", {"availableMinutes": 25})["sessionId"]
    head = _queue_ids(ctx, session_id)[0]

    deferral = _call(ctx, "practice.defer_not_now", {"practiceItemId": head, "sessionId": session_id})

    assert head not in _queue_ids(ctx, session_id)
    _at(monkeypatch, DAY1 + timedelta(days=deferral["backoffDays"], hours=1))
    assert head in _queue_ids(_ctx(vault.root), session_id)


def test_below_wb3_a_deferral_changes_no_serving(tmp_path, monkeypatch):
    never_stop_or_offer_draws(monkeypatch)
    older = create_daily_plan_vault(
        tmp_path / "older", learning_objects=ITEMS, plan_toml=QUIET, version=PROBE_ROUTER_FIXES_ALGORITHM_VERSION
    )
    _at(monkeypatch, DAY1)
    ctx = _ctx(older.root)
    session_id = _call(ctx, "start_session", {"availableMinutes": 25})["sessionId"]
    head = _queue_ids(ctx, session_id)[0]

    _call(ctx, "practice.defer_not_now", {"practiceItemId": head, "sessionId": session_id})

    assert head in _queue_ids(ctx, session_id)
