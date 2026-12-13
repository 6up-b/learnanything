"""Generated delayed checks: a delayed check published by its serve, opened or not, reaches no AD model input until
answered, and every door sees it again once it is.

From its serve to its answer the check is held for an assessment, as an exam item is (``exam_material.held_items``):
the class's own tests (``tests/test_assessment_hold.py``, ``tests/test_assessment_hold_census.py``) walk its doors for
both kinds. Here: adaptive difficulty's feature audit, with a control that reaches its model, and the end of the hold
at the answer.
"""

from __future__ import annotations

import json
from typing import Any

import pytest

from learnloop.followup_serve import identity
from learnloop.scheduling import lesson_delayed as LD
from tests.assessment_hold_helpers import RecordingModel, Stopped, make_held
from tests.teacher_te6_helpers import answer_check, due_clock


@pytest.fixture(params=["published", "opened"])
def withheld(request, tmp_path, monkeypatch):
    held = make_held(request.param, tmp_path, monkeypatch)
    return held.lesson, held.lesson.check(), request.param, held.key


def _ask(lesson: Any, model: RecordingModel, item_id: str) -> Any:
    from learnloop.tutor.tutor_qa import ask_question

    return ask_question(lesson.vault(), lesson.repository, model, context="practice", practice_item_id=item_id,
                        question_md="What is the answer?")


def test_ad_protection_withholds_it_from_every_ad_model_input(withheld):
    from learnloop.adaptive_difficulty.background import prepare_items
    from learnloop.adaptive_difficulty.outside import Clients
    from learnloop.adaptive_difficulty.protection import protection

    lesson, check, _state, key = withheld
    vault = lesson.vault()
    assert check.item_id in protection(vault, lesson.repository).ids
    model = RecordingModel()
    try:
        prepare_items(vault, lesson.repository, [check.item_id, "pi_eig_1"], clients=Clients(llm=model, decider=model))
    except Stopped:
        pass
    assert model.prompts, "the control item reached AD's model"
    assert key not in json.dumps(model.prompts)


def test_once_answered_the_tutor_and_ad_see_it_again(withheld):
    from learnloop.adaptive_difficulty.protection import protection
    from learnloop.content.sources.exam_material import held_item

    lesson, check, state, key = withheld
    if state == "published":
        identity.claim_serve(lesson.repository, check.item_id, surface="desktop", presentation_id=None,
                             clock=due_clock(check))
    answer_check(lesson, check.item_id, due_clock(check))
    assert held_item(lesson.repository, check.item_id) is None
    assert check.item_id not in protection(lesson.vault(), lesson.repository).ids
    model = RecordingModel()
    with pytest.raises(Stopped):
        _ask(lesson, model, check.item_id)
    assert key in json.dumps(model.prompts)
    assert LD.ANSWERED == LD.state(lesson.repository, lesson.check())["state"]
