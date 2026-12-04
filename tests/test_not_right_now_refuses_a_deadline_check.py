""""Not right now" is never offered on a question that is a measurement with a deadline, and the server refuses it.

Before, a deferral of an open check either ended it on the learner's word (recorded as a declined cold opportunity,
whether or not the learner had seen the question) or held it past the moment it fell due; the phone's waiting room
offered "Not right now" on such a question with nothing said. Now a due cold retry or certification check taken cold,
a due "Check once", the day's randomized check and an exam-class item refuse the deferral on every surface (the
practice serve offers no control and says why, the RPC refuses with ``not_deferrable`` and writes nothing, the waiting
room never lists one), and a check falling due later is served when it falls due, whatever the backoff of the
question put off.
"""

from __future__ import annotations

from datetime import timedelta

import pytest

from learnloop.attempts.reveal_ledger import record_reveal
from learnloop.db.repositories import Repository
from learnloop.vault.yaml_io import read_yaml, write_yaml
from learnloop_sidecar.errors import SidecarError
from tests.helpers import create_daily_plan_vault
from tests.ih2_lessons_compete_helpers import NO_CHECKS
from tests.not_right_now_helpers import (
    DAY1, ITEMS, at, call, check_on, later, queue_ids, row_counts, sidecar, task_status,
)
from tests.router_model_fakes import never_stop_or_offer_draws

CHECK_SENTENCE = "This is a check: answer it now, or leave it and it stays due."


@pytest.fixture
def vault(tmp_path, monkeypatch):
    never_stop_or_offer_draws(monkeypatch)
    at(monkeypatch, DAY1)
    return create_daily_plan_vault(tmp_path / "vault", learning_objects=ITEMS, plan_toml=NO_CHECKS)


def _refused_and_nothing_written(root, ctx, session_id: str | None, item_id: str) -> None:
    before = row_counts(root)
    with pytest.raises(SidecarError) as refused:
        call(ctx, "practice.defer_not_now", {"practiceItemId": item_id, "sessionId": session_id})
    assert refused.value.code == "not_deferrable"
    assert str(refused.value.message) == CHECK_SENTENCE
    assert row_counts(root) == before


@pytest.mark.parametrize("kind", ["certification_cold_probe", "cold_retry"])
def test_a_due_cold_check_offers_no_deferral_says_why_and_the_server_refuses_it(vault, kind):
    ctx = sidecar(vault.root)
    session_id = call(ctx, "start_session", {"availableMinutes": 25})["sessionId"]
    task_id = check_on(vault.root, "pi_extra_1", kind=kind, due=later(DAY1, hours=-1), expires=later(DAY1, hours=6))

    served = call(ctx, "get_practice_item", {"practiceItemId": "pi_extra_1", "sessionId": session_id})

    assert served["notRightNow"] == {"offered": False, "refusal": "check", "reason": CHECK_SENTENCE, "letsGo": True}
    _refused_and_nothing_written(vault.root, ctx, session_id, "pi_extra_1")
    _refused_and_nothing_written(vault.root, ctx, None, "pi_extra_1")
    assert task_status(vault.root, task_id) in ("pending", "served")


def test_a_check_whose_answer_was_shown_is_practice_now_and_may_be_put_off(vault):
    ctx = sidecar(vault.root)
    session_id = call(ctx, "start_session", {"availableMinutes": 25})["sessionId"]
    check_on(vault.root, "pi_extra_1", due=later(DAY1, hours=-2), expires=later(DAY1, hours=6))
    # A tutor answer after the check was set: the item cannot be taken cold, so this serve is ordinary practice.
    record_reveal(Repository(vault.root / "state.sqlite"), practice_item_id="pi_extra_1", source_kind="tutor_answer",
                  amount=1.0, learning_object_id="lo_extra")

    served = call(ctx, "get_practice_item", {"practiceItemId": "pi_extra_1", "sessionId": session_id})

    assert served["notRightNow"]["offered"] is True
    assert call(ctx, "practice.defer_not_now", {"practiceItemId": "pi_extra_1", "sessionId": session_id})["backoffDays"] == 1


def test_a_put_off_question_is_held_from_serving_for_its_backoff_and_served_again_after(vault, monkeypatch):
    ctx = sidecar(vault.root)
    session_id = call(ctx, "start_session", {"availableMinutes": 25})["sessionId"]
    first = call(ctx, "next_plan_item", {"sessionId": session_id, "serve": True})["step"]["practiceItemId"]

    deferral = call(ctx, "practice.defer_not_now", {"practiceItemId": first, "sessionId": session_id})

    # During the backoff neither the plan nor Today's list serves it.
    assert call(ctx, "next_plan_item", {"sessionId": session_id, "serve": True})["step"].get("practiceItemId") != first
    assert first not in queue_ids(ctx, session_id)
    at(monkeypatch, later(DAY1, hours=12))
    assert first not in queue_ids(sidecar(vault.root), session_id)
    # After it, it is served again.
    at(monkeypatch, later(DAY1, days=deferral["backoffDays"], hours=1))
    returned = sidecar(vault.root)
    later_session = call(returned, "start_session", {"availableMinutes": 25})["sessionId"]
    assert first in queue_ids(returned, later_session)


def test_a_check_falling_due_during_the_backoff_is_served_when_it_falls_due(vault, monkeypatch):
    ctx = sidecar(vault.root)
    session_id = call(ctx, "start_session", {"availableMinutes": 25})["sessionId"]
    call(ctx, "practice.defer_not_now", {"practiceItemId": "pi_extra_1", "sessionId": session_id})
    task_id = check_on(vault.root, "pi_extra_1", kind="cold_retry", due=later(DAY1, hours=3), expires=later(DAY1, hours=8))

    at(monkeypatch, later(DAY1, hours=4))
    due = sidecar(vault.root)

    assert "pi_extra_1" in queue_ids(due, session_id)
    served = call(due, "get_practice_item", {"practiceItemId": "pi_extra_1", "sessionId": session_id})
    assert served["intentCheck"]["kind"] == "cold_followup"
    assert served["notRightNow"]["offered"] is False
    assert task_status(vault.root, task_id) in ("pending", "served")


def test_an_exam_reserved_item_is_never_put_off(vault):
    ctx = sidecar(vault.root)
    session_id = call(ctx, "start_session", {"availableMinutes": 25})["sessionId"]
    Repository(vault.root / "state.sqlite").insert_exam_pool_items([{
        "id": "pool_1", "goal_id": "goal_exam", "practice_item_id": "pi_extra_2", "reserved_at": "2026-10-11T09:00:00Z",
    }])

    # Practice never serves it (the exam stays a fair test); a deferral naming it is refused all the same.
    _refused_and_nothing_written(vault.root, ctx, session_id, "pi_extra_2")
    _refused_and_nothing_written(vault.root, ctx, None, "pi_extra_2")


def test_a_due_check_once_is_never_put_off(tmp_path, monkeypatch):
    from tests.intent_fakes import NOW, make_intent_vault

    iv = make_intent_vault(tmp_path / "vault")
    at(monkeypatch, NOW)
    ctx = sidecar(iv.root)
    call(ctx, "set_intent", {"scopeKind": "practice_item", "scopeId": "pi_b1", "choice": "check_once"})
    at(monkeypatch, NOW + timedelta(days=8))
    session_id = call(ctx, "start_session", {})["sessionId"]

    served = call(ctx, "get_practice_item", {"practiceItemId": "pi_b1", "sessionId": session_id})

    assert served["intentCheck"]["cold"] is True
    assert served["notRightNow"]["refusal"] == "check"
    _refused_and_nothing_written(iv.root, ctx, session_id, "pi_b1")


def test_the_days_randomized_check_is_a_measurement_with_a_deadline(tmp_path):
    from learnloop.daily_plan import engine
    from learnloop.router_objective import checks as C
    from learnloop_sidecar.deferral_view import RANDOMIZED_CHECK, deadline_check

    from tests.daily_plan_fakes import record_attempt
    from tests.ro5_checks_helpers import _env

    env = _env(tmp_path)
    for _ in range(30):
        _record, step = engine.advance(env, serve=True)
        if step is None or step["kind"] != "item":
            pytest.skip("no check was administered")  # pragma: no cover
        with env.repository.connection() as connection:
            drawn = {str(entry["practice_item_id"]) for entry in C.administered(connection).values()}
        if step["practice_item_id"] in drawn:
            break
        assert deadline_check(env.vault, env.repository, step["practice_item_id"], now=env.clock.now()) is None
        env.clock.advance(2)
        record_attempt(env.repository, step["practice_item_id"], step["learning_object_id"], env.clock.now(),
                       session_id=env.session_id)

    assert deadline_check(env.vault, env.repository, step["practice_item_id"], now=env.clock.now()) == RANDOMIZED_CHECK


@pytest.fixture
def drills(tmp_path, monkeypatch):
    never_stop_or_offer_draws(monkeypatch)
    at(monkeypatch, DAY1)
    paths = create_daily_plan_vault(tmp_path / "vault", learning_objects={"lo_extra": [("pi_d1", 1.0), ("pi_d2", 1.0)]},
                                    plan_toml=NO_CHECKS)
    for item_path in paths.root.rglob("*.yaml"):
        item = read_yaml(item_path)
        if isinstance(item, dict) and "practice_mode" in item:
            item["practice_mode"] = "spoken_explain_back"
            item["expected_minutes"] = 1.0
            write_yaml(item_path, item)
    return paths


def test_the_phones_waiting_room_never_lists_a_check_with_a_deadline(drills):
    ctx = sidecar(drills.root)
    session_id = call(ctx, "start_session", {"availableMinutes": 25})["sessionId"]
    call(ctx, "set_plan_minutes", {"sessionId": session_id, "minutes": 25})
    listed = {entry["practiceItemId"] for entry in call(ctx, "adherence.launch_surface", {})["waitingRoom"]}
    assert listed
    checked = sorted(listed)[0]
    check_on(drills.root, checked, kind="cold_retry", due=later(DAY1, hours=-1), expires=later(DAY1, hours=6),
             learning_object_id=ctx.require_vault()[0].practice_items[checked].learning_object_id)

    room = {entry["practiceItemId"] for entry in call(sidecar(drills.root), "adherence.launch_surface", {})["waitingRoom"]}

    assert checked not in room
    assert room == listed - {checked}
