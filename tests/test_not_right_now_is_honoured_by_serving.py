"""A question put off with "Not right now" is not served again at once, by the plan or by Today's list.

The defect: the deferral was read only by the Ignition pick, so the plan's open block still held the served
question, Continue served it again at once, and the scheduler's queue ranked it as if it had not been put off.
"""

from __future__ import annotations

import json
from datetime import UTC, datetime, timedelta

import pytest

import learnloop.clock as clock_module
import learnloop_sidecar.handlers  # noqa: F401 -- populate METHOD_REGISTRY
from learnloop.algorithm_versions import (
    DELAYED_GENERATED_ALGORITHM_VERSION,
    PROBE_ROUTER_FIXES_ALGORITHM_VERSION,
    REVISED_PROBE_READING_ALGORITHM_VERSION,
    WB3_ALGORITHM_VERSION,
)
from learnloop.db.connection import connect
from learnloop_sidecar.context import SidecarContext
from learnloop_sidecar.registry import METHOD_REGISTRY
from tests.helpers import create_daily_plan_vault
from tests.ih2_lessons_compete_helpers import NO_CHECKS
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
    return create_daily_plan_vault(tmp_path / "vault", learning_objects=ITEMS, plan_toml=NO_CHECKS)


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


def _plan_events(root) -> list[tuple[str, str]]:
    with connect(root / "state.sqlite", read_only=True) as connection:
        return [(str(kind), str(detail)) for kind, detail in connection.execute(
            "SELECT kind, COALESCE(detail_json, '') FROM attention_block_events ORDER BY created_at, event_ordinal")]


@pytest.mark.parametrize("version", [
    PROBE_ROUTER_FIXES_ALGORITHM_VERSION, WB3_ALGORITHM_VERSION, REVISED_PROBE_READING_ALGORITHM_VERSION,
    DELAYED_GENERATED_ALGORITHM_VERSION,
])
def test_below_the_tag_a_deferral_changes_no_serving_and_no_plan(tmp_path, monkeypatch, version):
    never_stop_or_offer_draws(monkeypatch)
    older = create_daily_plan_vault(tmp_path / "older", learning_objects=ITEMS, plan_toml=NO_CHECKS, version=version)
    _at(monkeypatch, DAY1)
    ctx = _ctx(older.root)
    session_id = _call(ctx, "start_session", {"availableMinutes": 25})["sessionId"]
    first = _call(ctx, "next_plan_item", {"sessionId": session_id, "serve": True})["step"]
    events_before = _plan_events(older.root)

    _call(ctx, "practice.defer_not_now", {"practiceItemId": first["practiceItemId"], "sessionId": session_id})

    # The plan is as the deferral found it: nothing skipped, nothing advanced, and Continue serves the same question.
    assert _plan_events(older.root) == events_before
    assert not any(kind == "item_skipped" for kind, _detail in _plan_events(older.root))
    again = _call(ctx, "next_plan_item", {"sessionId": session_id, "serve": True})["step"]
    assert again.get("practiceItemId") == first["practiceItemId"]
    assert first["practiceItemId"] in _queue_ids(ctx, session_id)


def test_after_the_upgrade_a_question_put_off_below_the_tag_is_not_served_from_the_stored_plan(tmp_path, monkeypatch):
    from learnloop.algorithm_versions import NOT_RIGHT_NOW_ALGORITHM_VERSION
    from tests.helpers import set_algorithm_version

    never_stop_or_offer_draws(monkeypatch)
    older = create_daily_plan_vault(tmp_path / "older", learning_objects=ITEMS, plan_toml=NO_CHECKS,
                                    version=DELAYED_GENERATED_ALGORITHM_VERSION)
    _at(monkeypatch, DAY1)
    ctx = _ctx(older.root)
    session_id = _call(ctx, "start_session", {"availableMinutes": 25})["sessionId"]
    first = _call(ctx, "next_plan_item", {"sessionId": session_id, "serve": True})["step"]
    _call(ctx, "practice.defer_not_now", {"practiceItemId": first["practiceItemId"], "sessionId": session_id})
    events_before = _plan_events(older.root)

    set_algorithm_version(older, NOT_RIGHT_NOW_ALGORITHM_VERSION)
    _at(monkeypatch, DAY1 + timedelta(minutes=5))
    upgraded = _ctx(older.root)
    after = _call(upgraded, "next_plan_item", {"sessionId": session_id, "serve": True})["step"]

    # The served, unanswered question is let go for its backoff; what the plan recorded before stays as it was.
    assert after.get("practiceItemId") != first["practiceItemId"]
    events_after = _plan_events(older.root)
    assert events_after[:len(events_before)] == events_before
    assert {"practice_item_id": first["practiceItemId"], "reason": "learner_deferred"} in [
        json.loads(detail) for kind, detail in events_after[len(events_before):] if kind == "item_displaced"]


def test_a_deferral_from_the_phone_with_no_session_holds_the_planned_question(vault, monkeypatch):
    _at(monkeypatch, DAY1)
    ctx = _ctx(vault.root)
    session_id = _call(ctx, "start_session", {"availableMinutes": 25})["sessionId"]
    plan = _call(ctx, "get_daily_plan", {"sessionId": session_id})["plan"]
    planned = [item["practiceItemId"] for block in plan["blocks"] for item in block["items"]]
    assert planned

    _call(ctx, "practice.defer_not_now", {"practiceItemId": planned[0]})

    served = [_call(ctx, "next_plan_item", {"sessionId": session_id, "serve": True})["step"].get("practiceItemId")]
    assert planned[0] not in served
    plan = _call(ctx, "get_daily_plan", {"sessionId": session_id})["plan"]
    assert planned[0] not in [item["practiceItemId"] for block in plan["blocks"] for item in block["items"]]


def test_a_planned_question_with_a_check_due_later_is_held_for_its_backoff_and_the_check_served_when_due(
        vault, monkeypatch):
    # Only a check due now keeps a put-off question in the plan (it is a measurement, and the deferral would have been
    # refused). A check falling due later today exempted the question too, so Continue served it again at once.
    from tests.not_right_now_helpers import check_on, later, queue_ids

    _at(monkeypatch, DAY1)
    ctx = _ctx(vault.root)
    session_id = _call(ctx, "start_session", {"availableMinutes": 25})["sessionId"]
    first = _call(ctx, "next_plan_item", {"sessionId": session_id, "serve": True})["step"]["practiceItemId"]
    check_on(vault.root, first, kind="cold_retry", due=later(DAY1, hours=3), expires=later(DAY1, hours=8))

    _call(ctx, "practice.defer_not_now", {"practiceItemId": first})

    assert _call(ctx, "next_plan_item", {"sessionId": session_id, "serve": True})["step"].get("practiceItemId") != first
    _at(monkeypatch, later(DAY1, hours=4))
    due = _ctx(vault.root)
    assert first in queue_ids(due, session_id)
    served = _call(due, "get_practice_item", {"practiceItemId": first, "sessionId": session_id})
    assert served["intentCheck"]["kind"] == "cold_followup"
