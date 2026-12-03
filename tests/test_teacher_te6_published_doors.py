"""Teacher TE6: a delayed check published by its serve, opened or not, reaches no model and no other door until answered.

From its serve to its answer the check is an ordinary item file, so every door that loads an item by id could load
it. One decision governs them (``followup_serve.delayed_access``): tutor Q&A refuses it before building any context,
adaptive difficulty's protection withholds it from every AD model input (feature audit, forecasts, serve inputs),
and every sidecar method that takes an item id refuses it unless it is the item door itself or a step of answering
it that shows and sends nothing (``learnloop_sidecar.delayed_check_doors``). Once answered, all of them
see it again.
"""

from __future__ import annotations

import json
from types import SimpleNamespace
from typing import Any
from unittest import mock

import pytest

from learnloop.followup_serve import identity
from learnloop.scheduling import lesson_delayed as LD
from tests.teacher_fakes import close_turn, landed_turn, plan_turn
from tests.teacher_te6_helpers import (
    DelayedAuthor, DelayedLesson, answer_check, due_clock, force_arm, serve_today,
)

SENTINEL = "ZQPUBLISHEDKEY"


class KeyAuthor(DelayedAuthor):
    def run_followup_probe_authoring(self, context: Any) -> Any:
        authored = super().run_followup_probe_authoring(context)
        return authored.model_copy(update={"expected_answer_md": f"{SENTINEL} {authored.expected_answer_md}"})


class RecordingModel:
    """Every structured role on the plan's transport (so AD, which sends nothing to an unpriced model, sends too):
    records the prompt and stops the request there."""

    provider_name = "chatgpt_plan"
    provider_type = "chatgpt_plan"
    model = "doors-recording"

    def __init__(self) -> None:
        self.prompts: list[str] = []

    def supports(self, capability: str) -> bool:
        return True

    def complete(self, request: Any) -> Any:
        self.prompts.append(str(getattr(request, "prompt", request)))
        raise Stopped


class Stopped(Exception):
    pass


@pytest.fixture(params=["published", "opened"])
def withheld(request, tmp_path, monkeypatch):
    """A check published by its serve (and, ``opened``, taken on the desktop), not answered."""

    force_arm(monkeypatch, "generated")
    lesson = DelayedLesson(tmp_path, [plan_turn], author=KeyAuthor())
    lesson.act("reply", {"text": "Yes, go on."}, turns=[landed_turn("n1")])
    lesson.run_jobs()
    lesson.act("reply", {"text": "Thanks."}, turns=[close_turn("That is all for today.")])
    check = lesson.check()
    due = due_clock(check)
    serve_today(lesson, due)
    assert check.item_id in lesson.vault().practice_items
    if request.param == "opened":
        assert identity.claim_serve(lesson.repository, check.item_id, surface="desktop", presentation_id=None,
                                    clock=due).granted
    return lesson, check, request.param


def _ask(lesson: DelayedLesson, model: RecordingModel, item_id: str) -> Any:
    from learnloop.tutor.tutor_qa import ask_question

    return ask_question(lesson.vault(), lesson.repository, model, context="practice", practice_item_id=item_id,
                        question_md="What is the answer?")


def test_tutor_qa_refuses_it_before_building_any_context(withheld):
    from learnloop.tutor.tutor_qa import TutorQAError

    lesson, check, _state = withheld
    model = RecordingModel()
    with pytest.raises(TutorQAError):
        _ask(lesson, model, check.item_id)
    assert model.prompts == []
    assert lesson.rows("SELECT COUNT(*) FROM question_events WHERE practice_item_id = ?", (check.item_id,)) == [(0,)]
    # The control: the same call on an ordinary item of the LO reaches the model.
    with pytest.raises(Stopped):
        _ask(lesson, model, "pi_eig_1")
    assert model.prompts and SENTINEL not in json.dumps(model.prompts)


def test_ad_protection_withholds_it_from_every_ad_model_input(withheld):
    from learnloop.adaptive_difficulty.background import prepare_items
    from learnloop.adaptive_difficulty.outside import Clients
    from learnloop.adaptive_difficulty.protection import protection

    lesson, check, _state = withheld
    vault = lesson.vault()
    assert check.item_id in protection(vault, lesson.repository).ids
    model = RecordingModel()
    try:
        prepare_items(vault, lesson.repository, [check.item_id, "pi_eig_1"], clients=Clients(llm=model, decider=model))
    except Stopped:
        pass
    assert model.prompts, "the control item reached AD's model"
    assert SENTINEL not in json.dumps(model.prompts)


def _sidecar(lesson: DelayedLesson) -> Any:
    from learnloop_sidecar.context import SidecarContext

    ctx = SidecarContext()
    ctx.load(lesson.paths.root, maintenance=False)
    return ctx


def _rpc(ctx: Any, name: str, params: dict[str, Any]) -> dict[str, Any]:
    from learnloop_sidecar.server import _handle

    return _handle(ctx, {"jsonrpc": "2.0", "id": 1, "method": name, "params": params})


@pytest.mark.parametrize("name, params", [
    ("ask_tutor_question", {"context": "practice", "question": "What is the answer?"}),
    ("practice.request_hint", {"session_id": "s1", "submission_id": "sub-1"}),
    ("explain_practice_item", {}),
    ("practice.as_printed", {}),
])
def test_a_sidecar_method_that_would_show_or_send_it_is_refused(withheld, name, params):
    lesson, check, _state = withheld
    ctx = _sidecar(lesson)
    model = RecordingModel()
    with mock.patch("learnloop_sidecar.handlers.tutor_qa.ready_tutor_qa_provider",
                    lambda vault: ("doors", SimpleNamespace(ready=True), model)):
        response = _rpc(ctx, name, {**params, "practice_item_id": check.item_id})
    assert "error" in response, response
    assert response["error"]["data"]["code"] in {identity.GENERATED_PROBE_RESERVED, identity.GENERATED_PROBE_CLOSED}
    assert SENTINEL not in json.dumps(response) and model.prompts == []


def test_once_answered_the_tutor_and_ad_see_it_again(withheld):
    from learnloop.adaptive_difficulty.protection import protection
    from learnloop.followup_serve import delayed_access

    lesson, check, state = withheld
    if state == "published":
        identity.claim_serve(lesson.repository, check.item_id, surface="desktop", presentation_id=None,
                             clock=due_clock(check))
    answer_check(lesson, check.item_id, due_clock(check))
    assert delayed_access.may_show(lesson.repository, check.item_id)
    assert check.item_id not in protection(lesson.vault(), lesson.repository).ids
    model = RecordingModel()
    with pytest.raises(Stopped):
        _ask(lesson, model, check.item_id)
    assert SENTINEL in json.dumps(model.prompts)
    assert LD.ANSWERED == LD.state(lesson.repository, lesson.check())["state"]


#: The methods reviewed as open to a withheld delayed check (each says why in ``delayed_check_doors``). A method added to either
#: set changes this listing: a door that would show the check or send it to a model must not be added.
REVIEWED_OPEN = {
    "acknowledge_practice_submission", "get_practice_item", "get_probe_contract", "get_tutor_transcript",
    "open_queue_item", "placement_self_report", "plan_learner_pick", "practice.defer_not_now",
    "practice.record_hint_reveal", "record_ask_availability", "record_practice_usage", "record_self_grade_disclosure",
    "recover_practice_submission", "save_practice_draft", "skip_practice_item", "stop_probe_diagnosing",
    "submit_attempt", "submit_dont_know", "workbench.for_item",
}
REVIEWED_OPENED = {"workbench.bind", "workbench.open"}


def test_every_method_that_takes_an_item_is_refused_a_withheld_check_unless_reviewed(withheld):
    import learnloop_sidecar.handlers  # noqa: F401 - registers every method
    from learnloop_sidecar.delayed_check_doors import (
        DELAYED_CHECK_OPEN_METHODS, DELAYED_CHECK_OPENED_METHODS, ITEM_ID_FIELDS, delayed_check_refusal,
    )
    from learnloop_sidecar.registry import METHOD_REGISTRY

    lesson, check, state = withheld
    assert set(DELAYED_CHECK_OPEN_METHODS) == REVIEWED_OPEN
    assert set(DELAYED_CHECK_OPENED_METHODS) == REVIEWED_OPENED
    taking = {name for name, spec in METHOD_REGISTRY.items()
              if any(field in spec.params_model.model_fields for field in ITEM_ID_FIELDS)}
    assert REVIEWED_OPEN | REVIEWED_OPENED <= taking
    # Every one of them dispatches through the refusal (a host never reaches the bare handler).
    assert all(getattr(METHOD_REGISTRY[name].handler, "refuses_withheld_delayed_checks", False) for name in taking)
    named = SimpleNamespace(practice_item_id=check.item_id, item_id=check.item_id)
    refused = {name for name in taking if delayed_check_refusal(lesson.repository, name, named) is not None}
    expected = taking - REVIEWED_OPEN - (REVIEWED_OPENED if state == "opened" else set())
    assert refused == expected
    # The model doors among them, by name, so a reclassification cannot pass unnoticed.
    assert {"ask_tutor_question", "preview_tutor_opening", "practice.request_hint", "practice.answer_discriminating",
            "explain_practice_item", "figure.take_step", "request_teach_back", "start_teach_back",
            "submit_teach_back_turn", "request_rung_variant", "practice.as_printed"} <= refused
    # An ordinary item is never refused by it.
    ordinary = SimpleNamespace(practice_item_id="pi_eig_1", item_id="pi_eig_1")
    assert not {name for name in taking if delayed_check_refusal(lesson.repository, name, ordinary) is not None}
