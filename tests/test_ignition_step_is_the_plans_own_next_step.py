"""Today's Ignition step names no question of its own: pressing it serves the plan's next step through the router.

The defect: the launch surface ordered ``practice_item_state`` itself (due first, then lowest retrievability), put that
item's whole prompt on the Today card and opened it with no scheduler candidate: no router decision recorded the
pick, no exposure record covered the stem shown before the attempt, and the pick could be an item the router held as
a cold or delayed check, or exam material.
"""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path
from types import SimpleNamespace

import pytest

from learnloop.algorithm_versions import WB3_ALGORITHM_VERSION
from learnloop.daily_plan.adherence.ignition import build_launch_surface

FIXTURE_HEAD = Path(__file__).resolve().parents[1] / "fixtures" / "migration_head" / "state.sqlite"
WB3_CONFIG = SimpleNamespace(algorithms=SimpleNamespace(algorithm_version=WB3_ALGORITHM_VERSION))


@pytest.fixture
def conn(tmp_path: Path) -> sqlite3.Connection:
    db_path = tmp_path / "state.sqlite"
    db_path.write_bytes(FIXTURE_HEAD.read_bytes())
    connection = sqlite3.connect(db_path)
    yield connection
    connection.close()


def _active_item(conn: sqlite3.Connection, item_id: str, *, retrievability: float, due_at: str) -> None:
    conn.execute(
        "INSERT INTO practice_item_state (practice_item_id, difficulty, stability, retrievability, due_at, active, "
        "content_hash, last_attempt_at, updated_at) VALUES (?, 5.0, 2.0, ?, ?, 1, 'h', ?, ?)",
        (item_id, retrievability, due_at, "2026-11-20T10:00:00Z", "2026-11-20T10:00:00Z"),
    )


def test_the_ignition_step_names_no_item_and_shows_no_stem(conn: sqlite3.Connection) -> None:
    conn.execute("DELETE FROM practice_item_state")
    # The most overdue, least retrievable item: the one the old pick took first, here the item a cold check holds.
    _active_item(conn, "held_for_cold_check", retrievability=0.2, due_at="2026-11-01T00:00:00Z")
    _active_item(conn, "ordinary", retrievability=0.9, due_at="2026-12-20T00:00:00Z")

    surface = build_launch_surface(conn, WB3_CONFIG, "2026-11-25")
    step = surface["ignition_step"]

    assert step["kind"] == "plan_next"
    assert step["practice_item_id"] is None
    assert step["prompt"] is None
    assert "held_for_cold_check" not in json.dumps(surface)


def test_with_nothing_to_practise_the_ignition_step_resumes_the_desk(conn: sqlite3.Connection) -> None:
    conn.execute("DELETE FROM practice_item_state")
    conn.execute(
        "INSERT INTO desks (desk_id, title, position, version, created_at, updated_at, posture) "
        "VALUES ('desk_1', 'Bishop Ch. 10', 0, 1, '2026-11-20T10:00:00Z', '2026-11-24T10:00:00Z', 'syllabus')"
    )

    step = build_launch_surface(conn, WB3_CONFIG, "2026-11-25")["ignition_step"]

    assert step["kind"] == "desk_resume"
    assert step["practice_item_id"] is None
    assert step["desk_id"] == "desk_1"


def test_a_plan_step_still_carries_the_desk_to_fall_back_on(conn: sqlite3.Connection) -> None:
    conn.execute("DELETE FROM practice_item_state")
    _active_item(conn, "ordinary", retrievability=0.9, due_at="2026-11-20T00:00:00Z")
    conn.execute(
        "INSERT INTO desks (desk_id, title, position, version, created_at, updated_at, posture) "
        "VALUES ('desk_1', 'Bishop Ch. 10', 0, 1, '2026-11-20T10:00:00Z', '2026-11-24T10:00:00Z', 'syllabus')"
    )

    step = build_launch_surface(conn, WB3_CONFIG, "2026-11-25")["ignition_step"]

    # Whether the plan has a question today is the router's to say when the step is pressed; with none, the
    # client opens this desk instead.
    assert step["kind"] == "plan_next"
    assert step["desk_id"] == "desk_1"


def _row_counts(root: Path) -> dict[str, int]:
    from learnloop.db.connection import connect

    with connect(root / "state.sqlite", read_only=True) as connection:
        tables = [str(row[0]) for row in connection.execute(
            "SELECT name FROM sqlite_master WHERE type = 'table' AND name NOT LIKE 'sqlite_%'")]
        return {table: int(connection.execute(f'SELECT COUNT(*) FROM "{table}"').fetchone()[0]) for table in tables}


def test_reading_the_ignition_card_records_nothing_and_pressing_it_is_the_plans_recorded_serve(tmp_path, monkeypatch):
    # The card is a read: no decision record, presentation, offer, serve input or exposure is written by showing it
    # (the stem it once showed was an unrecorded exposure). Pressing it is the plan's own serve, recorded as one.
    from datetime import UTC, datetime

    import learnloop.clock as clock_module
    import learnloop_sidecar.handlers  # noqa: F401 -- populate METHOD_REGISTRY
    from learnloop_sidecar.context import SidecarContext
    from learnloop_sidecar.registry import METHOD_REGISTRY
    from tests.helpers import create_daily_plan_vault
    from tests.ih2_lessons_compete_helpers import QUIET
    from tests.router_model_fakes import never_stop_or_offer_draws

    never_stop_or_offer_draws(monkeypatch)
    monkeypatch.setattr(clock_module.SystemClock, "now", lambda _self: datetime(2026, 10, 12, 9, 0, tzinfo=UTC))
    paths = create_daily_plan_vault(tmp_path / "vault", learning_objects={"lo_extra": [("pi_extra_1", 2.0)]},
                                    plan_toml=QUIET)
    ctx = SidecarContext()
    ctx.load(paths.root)
    ctx.grading_provider_override = "manual"

    def call(name: str, params: dict):
        spec = METHOD_REGISTRY[name]
        return spec.handler(ctx, spec.params_model.model_validate(params))

    session_id = call("start_session", {"availableMinutes": 25})["sessionId"]
    call("get_daily_plan", {"sessionId": session_id})
    from tests.not_right_now_helpers import stored_rows

    before = _row_counts(paths.root)
    stored = stored_rows(paths.root)

    surface = call("adherence.launch_surface", {})

    assert surface["ignitionStep"]["kind"] == "plan_next" and surface["ignitionStep"]["practiceItemId"] is None
    assert stored_rows(paths.root) == stored

    step = call("next_plan_item", {"sessionId": session_id, "serve": True})["step"]
    after = _row_counts(paths.root)

    assert step["kind"] == "item" and step.get("presentationId")
    assert after["plan_presentations"] == before["plan_presentations"] + 1
