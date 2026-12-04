"""Items held for an assessment: an exam item in its goal's reserved pool, and a lesson's delayed check from its serve
to its answer (owner, Dec 3 2026: "treat delayed checks as exam items, so all help is refused").

One fact holds both (``exam_material.held_items``), and every door asks it: no help of any kind (hints, the approach
map, workbench help and Check my work, the explanation, the printed copy, the tutor), no key, rubric or hints in the
item's detail, and the answer is graded, never self-graded (the key is never shown before the answer is recorded).
Membership ends with the administration: the exam pool's release, or the check's answer. Each test runs on an exam
item and on a delayed check published (not opened) and opened, beside an ordinary item that the class never touches.
"""

from __future__ import annotations

import json
from types import SimpleNamespace
from unittest import mock

import pytest

from learnloop.followup_serve import identity
from tests.assessment_hold_helpers import (
    ORDINARY, STATES, Held, RecordingModel, Stopped, make_held,
)
from tests.assessment_hold_helpers import code as _code
from tests.assessment_hold_helpers import rpc as _rpc
from tests.assessment_hold_helpers import sidecar as _sidecar
from tests.teacher_te6_helpers import answer_check


@pytest.fixture(params=STATES)
def held(request, tmp_path, monkeypatch) -> Held:
    return make_held(request.param, tmp_path, monkeypatch)


def test_one_fact_holds_both_and_lets_go_when_the_administration_ends(held):
    from learnloop.content.sources import exam_material as EM

    repository = held.lesson.repository
    assert EM.held_items(repository).get(held.item_id) == held.kind
    assert EM.held_item(repository, held.item_id) and not EM.held_item(repository, ORDINARY)
    if held.kind == "exam":
        from learnloop.goals.exam_pool import release_exam_pool

        goal_id = held.lesson.rows("SELECT goal_id FROM exam_pool_items WHERE practice_item_id = ?",
                                   (held.item_id,))[0][0]
        release_exam_pool(repository, goal_id)
    else:
        if held.state == "published":
            identity.claim_serve(repository, held.item_id, surface="desktop", presentation_id=None, clock=held.clock)
        answer_check(held.lesson, held.item_id, held.clock)
    assert not EM.held_item(repository, held.item_id) and held.item_id not in EM.held_items(repository)


def test_a_held_item_is_a_cold_administration_with_no_grounding(held):
    from learnloop.instructional.policy import EXAM_RESERVED_NOTE, cold_administration_open, cold_notes

    repository = held.lesson.repository
    assert cold_administration_open(repository, held.item_id)
    assert EXAM_RESERVED_NOTE in cold_notes(repository, held.item_id)
    assert not cold_administration_open(repository, ORDINARY)


def test_the_tutor_refuses_a_held_item_before_building_any_context(held):
    from learnloop.tutor.tutor_qa import TutorQAError, ask_question

    lesson = held.lesson
    model = RecordingModel()
    with pytest.raises(TutorQAError):
        ask_question(lesson.vault(), lesson.repository, model, context="practice", practice_item_id=held.item_id,
                     question_md="What is the answer?")
    assert model.prompts == []
    assert lesson.rows("SELECT COUNT(*) FROM question_events WHERE practice_item_id = ?", (held.item_id,)) == [(0,)]
    with pytest.raises(Stopped):
        ask_question(lesson.vault(), lesson.repository, model, context="practice", practice_item_id=ORDINARY,
                     question_md="Which vector does it stretch?")
    assert model.prompts and held.key not in json.dumps(model.prompts)


HELP_METHODS = [
    ("ask_tutor_question", {"context": "practice", "question": "What is the answer?"}),
    ("preview_tutor_opening", {}),
    ("practice.request_hint", {"session_id": "s1", "submission_id": "sub-1"}),
    ("explain_practice_item", {}),
    ("practice.as_printed", {}),
    ("request_rung_variant", {"direction": "easier"}),
    ("record_self_grade_disclosure", {"session_id": "s1", "submission_id": "sub-1", "answer_md": "an answer"}),
]


@pytest.mark.parametrize("name, params", HELP_METHODS, ids=[name for name, _ in HELP_METHODS])
def test_every_help_door_by_id_refuses_a_held_item_and_no_ordinary_one(held, name, params):
    ctx = _sidecar(held.lesson)
    model = RecordingModel()
    with mock.patch("learnloop_sidecar.handlers.tutor_qa.ready_tutor_qa_provider",
                    lambda vault: ("hold", SimpleNamespace(ready=True), model)):
        refused = _rpc(ctx, name, {**params, "practice_item_id": held.item_id})
        ordinary = _rpc(ctx, name, {**params, "practice_item_id": ORDINARY})
    assert _code(refused) == "assessment_held", refused
    assert held.key not in json.dumps(refused) and held.key not in json.dumps(model.prompts)
    assert _code(ordinary) != "assessment_held"


def test_a_held_items_detail_carries_no_key_rubric_or_hints_and_says_why(held):
    from learnloop_sidecar.handlers.serializers import practice_item_detail

    lesson = held.lesson
    detail = practice_item_detail(lesson.vault(), lesson.repository, held.item_id)
    assert detail["assessmentHold"] == {"kind": held.kind}
    assert detail["expectedAnswer"] is None and detail["rubric"] is None and detail["hints"] == []
    assert held.key not in json.dumps({key: value for key, value in detail.items() if key not in {"prompt",
                                                                                                   "presentation"}})
    ordinary = practice_item_detail(lesson.vault(), lesson.repository, ORDINARY)
    assert ordinary["assessmentHold"] is None and ordinary["expectedAnswer"] and ordinary["rubric"]


def test_no_approach_map_is_built_or_scheduled_for_a_held_item(held):
    from learnloop.hints import map_builder

    lesson = held.lesson
    vault = lesson.vault()
    model = RecordingModel()
    outcome = map_builder.build_map(vault, lesson.repository, held.item_id, trigger="serve", client=model)
    assert outcome.status == "held" and model.prompts == []
    assert map_builder.schedule_build_on_serve(vault, lesson.repository.sqlite_path, held.item_id,
                                               client=model) is None
    assert model.prompts == []
    # The control: an ordinary item's build reaches the model.
    try:
        map_builder.build_map(vault, lesson.repository, ORDINARY, trigger="serve", client=model)
    except Stopped:
        pass
    assert model.prompts, "an ordinary item's approach map reached its model"


def test_check_my_work_and_workbench_help_on_an_opened_check_send_nothing(held):
    if held.state != "opened":
        pytest.skip("Work in Steps opens on a check only once it was opened on the device")
    lesson = held.lesson
    ctx = _sidecar(lesson)
    model = RecordingModel()
    ctx.workbench_check_client = model
    session = _rpc(ctx, "start_session", {"energy": "medium"})["result"]["sessionId"]
    opened = _rpc(ctx, "workbench.open", {"origin": "practice", "entry": "practice_screen",
                                          "practiceItemId": held.item_id, "practiceSessionId": session,
                                          "stemMd": lesson.vault().practice_items[held.item_id].prompt})
    assert "error" not in opened, opened
    steps = opened["result"]["session"]["sessionId"]
    for name, params in (("workbench.check", {"session_id": steps}),
                         ("workbench.request_help", {"session_id": steps})):
        response = _rpc(ctx, name, params)
        assert _code(response) == "assessment_held", (name, response)
    assert model.prompts == []


def test_a_held_item_is_graded_never_self_graded(held):
    if held.state != "opened":
        pytest.skip("only an opened check is answered on the practice screen")
    lesson = held.lesson
    ctx = _sidecar(lesson)
    session = _rpc(ctx, "start_session", {"energy": "medium"})["result"]["sessionId"]
    base = {"session_id": session, "practice_item_id": held.item_id, "submission_id": "sub-held",
            "answer_md": "(1, 0), by four", "attempt_type": "independent_attempt", "hints_used": 0}
    graded_self = _rpc(ctx, "submit_attempt", {**base, "self_grade": {"criterion_points": {}, "confidence": 3}})
    assert _code(graded_self) == "assessment_held", graded_self
    with mock.patch("learnloop_sidecar.handlers.practice.ready_grading_provider",
                    lambda vault, override=None: ("down", SimpleNamespace(ready=False), None)):
        waiting = _rpc(ctx, "submit_attempt", base)
    assert _code(waiting) == "grading_unavailable_held", waiting
    assert waiting["error"]["data"].get("retryable") is True
    assert held.key not in json.dumps([graded_self, waiting])
    assert lesson.rows("SELECT COUNT(*) FROM practice_attempts WHERE practice_item_id = ?", (held.item_id,)) == [(0,)]
