"""Lessons you can find: the lesson option's reason (display only), and "Teach me this" writing no router row.

The "Something else" panel's lesson option carries its candidate's stored reason in words and as its code (``why``,
``reason``), shown beside it; ``offered_json`` never keeps them, so a preference row keeps its shape. "Teach me this"
on feedback opens a learner-picked lesson through the existing open path and nothing else: no
``router_learner_preferences`` row, no change to a waiting offer, the router's decisions or the acceptance model's
inputs. Fakes only; no model call.
"""

from __future__ import annotations

from datetime import timedelta
from typing import Any

import pytest

from learnloop.algorithm_versions import LATEST_ALGORITHM_VERSION
from learnloop.daily_plan import learner_action as LA
from learnloop.daily_plan.engine import advance
from learnloop.db.stores import router as router_store
from learnloop.router import lesson_suggestions as LS
from learnloop.router_objective import preferences as PF

from tests.daily_plan_fakes import record_attempt
from tests.router_mixture_helpers import mixture_env
from tests.router_model_fakes import fake_runtime
from tests.te3b_offers_helpers import offerable  # noqa: F401 - the fixture

QUIET = "[router_objective]\nstop_coin = 0.0\n"

pytestmark = pytest.mark.usefixtures("offerable")


def _env(tmp_path):
    env = mixture_env(tmp_path, fake_runtime(), version=LATEST_ALGORITHM_VERSION, toml=QUIET, session_id="s1")
    _record, step = advance(env, serve=True)
    assert step["kind"] == "item"
    return env


def _lesson(live: LA.Options) -> LA.Option:
    return next(option for option in live.options if option.kind == LA.LESSON)


def test_the_lesson_option_carries_its_reason_for_display_only(tmp_path):
    env = _env(tmp_path)
    live = LA.options(env)
    lesson = _lesson(live)
    assert lesson.why and lesson.reason in ("new_goal", "cold_failing", "below_band", "cold_missed")
    shown = live.view()["options"][[o.kind for o in live.options].index(LA.LESSON)]
    assert shown["why"] == lesson.why and shown["reason"] == lesson.reason
    # offered_json keeps its shape: refs and numbers, never the words.
    assert {key for option in live.offered()["options"] for key in option} == {
        "kind", "ref", "minutes", "propensity", "plans_pick", "servable"}


@pytest.fixture
def offer_first(monkeypatch):
    """The mix serves the pinned offer (lo_diag) whenever it is in the support, at its exact logged probability."""

    from dataclasses import replace

    from learnloop.router_objective import mix

    real = mix.draw

    def fake(support, parts, weights, epsilon, seed):
        drawn = real(support, parts, weights, epsilon, seed)
        match = next((option for option in support if str(option).startswith("lesson_offer:lo_diag")), None)
        return replace(drawn, chosen=match, propensity=drawn.pi[match]) if match is not None else drawn

    monkeypatch.setattr(mix, "draw", fake)


def _waiting_offer(env) -> dict[str, Any]:
    from learnloop.router_objective import mix
    from tests.router_mixture_helpers import rows

    for _ in range(8):
        env.clock.advance(2)
        _record, step = advance(env, serve=False)
        if any(row["policy"] == mix.POLICY for row in rows(env)):
            assert step["kind"] == "lesson_offer"
            return step
        _record, step = advance(env, serve=True)
        record_attempt(env.repository, step["practice_item_id"], step["learning_object_id"], env.clock.now(),
                       session_id=env.session_id)
    raise AssertionError("the objective never decided a boundary")


def _router_tables(env) -> dict[str, list[tuple[Any, ...]]]:
    """What the router and its readers read: the preference ledger, the decisions and their receipts, the plan's blocks
    and their events (the waiting offer)."""

    with env.repository.connection() as connection:
        names = [row[0] for row in connection.execute(
            "SELECT name FROM sqlite_master WHERE type = 'table' AND (name LIKE 'router_%' OR name LIKE 'attention_%' "
            "OR name LIKE 'daily_plan%')").fetchall()]
        return {name: [tuple(row) for row in connection.execute(f'SELECT * FROM "{name}" ORDER BY rowid')]
                for name in sorted(names)}


def _acceptance(env) -> tuple[Any, Any]:
    with env.repository.connection() as connection:
        rows = router_store.learner_preference_rows(connection)
    state, counts = PF.replay(rows)
    return LS.unprompted_observations(rows), ({k: (m.tolist(), c.tolist()) for k, (m, c) in state.kinds.items()}, counts)


def test_teach_me_this_opens_the_lesson_and_writes_no_router_row(tmp_path, offer_first):
    """With an offer on another topic waiting and a scored topic missed, "Teach me this" (the existing learner-picked
    open) changes nothing the router, its LLM policy, the preference report or a lesson's diagnosis-led sources read."""

    from learnloop.daily_plan import engine as E
    from learnloop.teacher import service as S
    from learnloop.vault.loader import load_vault
    from tests.teacher_fakes import TeacherFake, clients, plan_turn
    from tests.ux_phase1_support import set_config

    env = _env(tmp_path)
    step = _waiting_offer(env)
    env.clock.advance(1)
    record_attempt(env.repository, "pi_m2a", "lo_m2", env.clock.now() - timedelta(seconds=5), session_id=env.session_id)
    set_config(env.vault.root, {("teacher", "enabled"): True})
    before, acceptance = _router_tables(env), _acceptance(env)
    assert any(name == "router_learner_preferences" for name in before)
    view = S.open_lesson(load_vault(env.vault.root), env.repository, entry="learning_object",
                         learning_object_ids=["lo_m2"], clients=clients(TeacherFake([plan_turn])))
    assert view["lesson_id"] and not view["closed"]
    assert _router_tables(env) == before
    assert _acceptance(env) == acceptance
    record = E.latest_today(env)
    assert record.open_lesson_offer() is not None and record.open_lesson_offer().id == step["block_id"]
