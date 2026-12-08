"""UX-97: a lesson the learner named is never swapped for another.

"Something else would help" sends the ref of the option it showed. When the plan no longer offers that lesson (its
candidate changed since the panel was read), the choice is refused with ``no_longer_available`` before anything is
written, on the desktop and on the phone: no lesson of another topic opens, and no ``router_*``, ``attention_*`` or
``daily_plan*`` row changes. A current ref still opens its own topic. Other kinds keep their substitution (the
orchestrator's ruling on the design's question 7). Fakes only; no model call.
"""

from __future__ import annotations

from typing import Any

import pytest

from learnloop.algorithm_versions import LATEST_ALGORITHM_VERSION
from learnloop.daily_plan import learner_action as LA
from learnloop.daily_plan.engine import advance
from learnloop.daily_plan.lesson_offer import offer_ref
from learnloop.scheduling.device_eligibility import PlanStepFilter

from tests.router_mixture_helpers import mixture_env
from tests.router_model_fakes import fake_runtime
from tests.te3b_offers_helpers import offerable  # noqa: F401 - the fixture

QUIET = "[router_objective]\nstop_coin = 0.0\n"

pytestmark = pytest.mark.usefixtures("offerable")


def _env(tmp_path):
    env = mixture_env(tmp_path, fake_runtime(), version=LATEST_ALGORITHM_VERSION, toml=QUIET, session_id="s1")
    _record, step = advance(env, serve=True)
    assert step["kind"] == "item"
    # Mid-block: no offer is waiting, so the lesson option is the router's candidate, not its drawn pick.
    advance(env, serve=True)
    return env


def _lesson(env) -> LA.Option:
    return next(option for option in LA.options(env).options if option.kind == LA.LESSON)


def _stale_ref(env, current: LA.Option) -> str:
    """A lesson on a topic of this vault that the plan does not offer now (as a panel read earlier would show it)."""

    shown = current.ref[len(LA.LESSON_OFFER_PREFIX):]
    other = next(lo for lo in sorted(env.vault.learning_objects) if lo != shown)
    return offer_ref(other)


def _tables(env) -> dict[str, list[tuple[Any, ...]]]:
    """Every table the router and its readers read, row for row."""

    with env.repository.connection() as connection:
        names = [row[0] for row in connection.execute(
            "SELECT name FROM sqlite_master WHERE type = 'table' AND (name LIKE 'router_%' OR name LIKE 'attention_%' "
            "OR name LIKE 'daily_plan%')").fetchall()]
        return {name: [tuple(row) for row in connection.execute(f'SELECT * FROM "{name}" ORDER BY rowid')]
                for name in sorted(names)}


def _lessons(env) -> int:
    with env.repository.connection() as connection:
        return int(connection.execute("SELECT COUNT(*) FROM lessons").fetchone()[0])


@pytest.mark.parametrize("surface", ["today", "feedback", "offer_page", "phone_feedback", "phone_today"])
def test_a_stale_lesson_ref_is_refused_and_writes_nothing(tmp_path, surface):
    env = _env(tmp_path)
    if surface.startswith("phone_"):
        env.device = PlanStepFilter(device_filter=None)
    current = _lesson(env)
    stale = _stale_ref(env, current)
    before, lessons = _tables(env), _lessons(env)
    assert any(name.startswith("router_") for name in before) and any(name.startswith("daily_plan") for name in before)
    with pytest.raises(LA.PreferenceError) as refused:
        LA.choose(env, kind=LA.LESSON, ref=stale, surface=surface, attempt_id="a1", note_md="kept as typed",
                  preference_id="p_stale")
    assert refused.value.code == "no_longer_available"
    assert _tables(env) == before
    assert _lessons(env) == lessons


def test_a_stale_lesson_ref_never_opens_the_plans_current_lesson(tmp_path):
    """The swap UX-97 named: the refusal is the answer, never the router's topic in place of the one shown."""

    env = _env(tmp_path)
    current = _lesson(env)
    with pytest.raises(LA.PreferenceError):
        LA.choose(env, kind=LA.LESSON, ref=_stale_ref(env, current), surface="today", attempt_id=None, note_md=None,
                  preference_id="p_stale")
    with env.repository.connection() as connection:
        assert connection.execute("SELECT COUNT(*) FROM router_learner_preferences").fetchone()[0] == 0


def test_a_current_lesson_ref_still_opens_its_own_topic(tmp_path):
    env = _env(tmp_path)
    current = _lesson(env)
    result = LA.choose(env, kind=LA.LESSON, ref=current.ref, surface="today", attempt_id=None, note_md=None,
                       preference_id="p_current")
    assert result.outcome == "lesson" and result.ref == current.ref
    assert result.lesson["learning_object_ids"] == [current.ref[len(LA.LESSON_OFFER_PREFIX):]]


def test_a_lesson_choice_with_no_ref_takes_the_plans_lesson_as_before(tmp_path):
    env = _env(tmp_path)
    current = _lesson(env)
    result = LA.choose(env, kind=LA.LESSON, ref=None, surface="today", attempt_id=None, note_md=None,
                       preference_id="p_none")
    assert result.outcome == "lesson" and result.ref == current.ref
