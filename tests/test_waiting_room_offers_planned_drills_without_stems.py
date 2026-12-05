"""The phone's waiting room gets its entries from the server, with no stem, and only micro-drills.

Before, the phone built the waiting room from the plan's items: it showed each item's ``promptPreview`` (the question
itself) before anything served it, defaulted every ordinary recall question to a "setup-only" drill, and opened the
entry by id with no scheduler candidate and no plan presentation.
"""

from __future__ import annotations

from datetime import UTC, datetime
from types import SimpleNamespace

import pytest

import learnloop.clock as clock_module
import learnloop_sidecar.handlers  # noqa: F401 -- populate METHOD_REGISTRY
from learnloop.db.connection import connect
from learnloop.vault.yaml_io import read_yaml, write_yaml
from learnloop_sidecar.context import SidecarContext
from learnloop_sidecar.registry import METHOD_REGISTRY
from tests.helpers import create_daily_plan_vault
from tests.ih2_lessons_compete_helpers import NO_CHECKS
from tests.router_model_fakes import never_stop_or_offer_draws

DAY1 = datetime(2026, 10, 12, 9, 0, tzinfo=UTC)
ITEMS = {"lo_extra": [("pi_spoken", 1.0), ("pi_recall_short", 1.0)]}


def _call(ctx: SidecarContext, name: str, params: dict):
    spec = METHOD_REGISTRY[name]
    return spec.handler(ctx, spec.params_model.model_validate(params))


@pytest.fixture
def ctx(tmp_path, monkeypatch):
    never_stop_or_offer_draws(monkeypatch)
    monkeypatch.setattr(clock_module.SystemClock, "now", lambda _self: DAY1)
    paths = create_daily_plan_vault(tmp_path / "vault", learning_objects=ITEMS, plan_toml=NO_CHECKS)
    # Every question is a one-minute spoken explain-back but one ordinary short answer of the same length.
    for item_path in paths.root.rglob("*.yaml"):
        item = read_yaml(item_path)
        if not isinstance(item, dict) or "practice_mode" not in item or item.get("id") == "pi_recall_short":
            continue
        item["practice_mode"] = "spoken_explain_back"
        item["expected_minutes"] = 1.0
        write_yaml(item_path, item)
    context = SidecarContext()
    context.load(paths.root)
    context.grading_provider_override = "manual"
    return context


def _planned(ctx: SidecarContext) -> set[str]:
    session_id = _call(ctx, "start_session", {"availableMinutes": 25})["sessionId"]
    _call(ctx, "set_plan_minutes", {"sessionId": session_id, "minutes": 25})
    plan = _call(ctx, "get_daily_plan", {"sessionId": session_id})["plan"]
    return {item["practiceItemId"] for block in plan["blocks"] for item in block["items"]}


def _open_session(ctx: SidecarContext) -> str:
    with connect(ctx.require_vault()[1].sqlite_path, read_only=True) as connection:
        return str(connection.execute("SELECT id FROM sessions WHERE ended_at IS NULL").fetchone()[0])


def test_the_waiting_room_names_planned_drills_without_their_stems(ctx):
    planned = _planned(ctx)

    room = _call(ctx, "adherence.launch_surface", {})["waitingRoom"]

    assert room and {entry["practiceItemId"] for entry in room} == planned - {"pi_recall_short"}
    assert {entry["kind"] for entry in room} == {"spoken_explain_back"}
    assert "Question" not in str(room)
    assert set(room[0]) == {"practiceItemId", "title", "kind", "estimatedSeconds"}


def test_an_entry_opens_through_the_plans_recorded_serving(ctx):
    _planned(ctx)
    session_id = _open_session(ctx)
    entry = _call(ctx, "adherence.launch_surface", {})["waitingRoom"][0]["practiceItemId"]

    step = _call(ctx, "plan_learner_pick", {"sessionId": session_id, "practiceItemId": entry})["step"]

    assert step["practiceItemId"] == entry and step.get("presentationId")
    with connect(ctx.require_vault()[1].sqlite_path, read_only=True) as connection:
        assert connection.execute("SELECT COUNT(*) FROM plan_presentations WHERE practice_item_id = ?", (entry,)
                                  ).fetchone()[0] == 1


def test_no_mode_defaults_to_a_setup_only_drill():
    from learnloop.daily_plan.adherence.waiting_room import waiting_room_entries

    planned = [SimpleNamespace(practice_item_id=item_id, learning_object_id="lo", est_minutes=1.0, resolved=False,
                               displaced=False) for item_id in ("a", "b")]
    items = {"a": SimpleNamespace(practice_mode="short_answer"), "b": SimpleNamespace(practice_mode="setup_only")}

    assert [entry["practice_item_id"] for entry in waiting_room_entries(planned, items, {}, ())] == ["b"]
