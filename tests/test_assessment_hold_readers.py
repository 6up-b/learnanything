"""Live-vault readers must ask the assessment class, including maintenance and evaluation tools."""

from types import SimpleNamespace
from unittest import mock

import pytest

from tests.assessment_hold_helpers import ORDINARY, STATES, RecordingModel, code, make_held, rpc, sidecar


def commit_with_fake_grader(vault, repository, draft, **kwargs):
    from learnloop.attempts.attempts import ApplyAttemptInput, apply_attempt
    from learnloop.attempts.grading import vault_grading_calibration_identity
    from learnloop.ids import new_ulid
    from learnloop.teacher.checks import grade_answer

    attempt_id = new_ulid()
    grade = grade_answer(vault, repository, kwargs["ai_client"], item=vault.practice_items[draft.practice_item_id],
                         attempt_id=attempt_id, answer=draft.learner_answer_md)[0]
    return apply_attempt(vault, repository, ApplyAttemptInput(
        draft=draft, attempt_id=attempt_id, grade=grade, grading_source="ai",
        grader_identity=vault_grading_calibration_identity()))


@pytest.fixture(params=STATES)
def held(request, tmp_path, monkeypatch):
    return make_held(request.param, tmp_path, monkeypatch)


def test_core_self_grade_refuses_held_item(held):
    from learnloop.attempts.attempts import AttemptDraft, AttemptValidationError, SelfGradeInput, complete_self_graded_attempt

    with pytest.raises(AttemptValidationError, match="assessment"):
        complete_self_graded_attempt(
            held.lesson.vault(), held.lesson.repository,
            AttemptDraft(practice_item_id=held.item_id, learner_answer_md="My draft"),
            SelfGradeInput(criterion_points={}, confidence=3), clock=held.clock,
        )
    assert held.lesson.rows("SELECT COUNT(*) FROM practice_attempts WHERE practice_item_id = ?", (held.item_id,)) == [(0,)]


@pytest.mark.parametrize("judge", ["heuristic", "llm", "decider"])
def test_method_phrasing_excludes_held_from_models_reports_and_proposals(held, judge):
    from learnloop.content.proposals.method_phrasing import candidate_items, run_method_phrasing

    vault = held.lesson.vault()
    # YAML activity is not membership: exercise the same active item on every kind of hold.
    item = vault.practice_items[held.item_id]
    vault.practice_items[item.id] = item.model_copy(update={"status": "active"})
    llm = RecordingModel()
    decider = SimpleNamespace(provider_name="openrouter_decider", model="fake",
                              settings=SimpleNamespace(price_per_million_input=0.02), decide=mock.Mock())
    assert held.item_id not in {row.id for row in candidate_items(vault)}
    assert ORDINARY in {row.id for row in candidate_items(vault)}
    for dry_run in (True, False):
        report = run_method_phrasing(vault, judge=judge, item_ids=[held.item_id], propose=True,
                                    dry_run=dry_run, clients={"llm": llm, "decider": decider})
        assert report["items"] == 0
        assert not report.get("repairs") and not report.get("flagged") and not report.get("heuristic_flags")
    assert not llm.prompts and not decider.decide.called


def test_tui_keeps_held_draft_without_rendering_the_key(tmp_path, monkeypatch):
    import asyncio

    from textual.app import App

    from learnloop.attempts.attempts import AttemptDraft
    from learnloop.scheduling.scheduler import ScheduledItem
    from learnloop.tui.screens.feedback import FeedbackScreen
    from learnloop.tui.state import TuiState

    held = make_held("opened", tmp_path, monkeypatch)
    vault = held.lesson.vault()
    item = vault.practice_items[held.item_id]
    state = TuiState(vault.root, vault, held.lesson.repository)
    scheduled = ScheduledItem(item.id, item.learning_object_id, 1, {}, None, "short_answer", [])
    draft = AttemptDraft(practice_item_id=item.id, learner_answer_md="My kept draft", submission_id="tui-held")
    feedback = FeedbackScreen(state, scheduled, draft)
    monkeypatch.setattr(feedback, "_grading_provider", lambda: ("fake", SimpleNamespace(ready=False), None))
    monkeypatch.setattr(state, "refresh", lambda: None)
    monkeypatch.setattr(feedback, "_run_inline_diagnosis", lambda result: None)
    monkeypatch.setattr("learnloop.tui.screens.feedback.run_post_attempt_pipeline",
                        lambda *args, **kwargs: SimpleNamespace(followup=None))

    async def scenario():
        app = App()
        async with app.run_test() as pilot:
            await app.push_screen(feedback)
            await pilot.pause()
            assert not feedback.query("#expected-answer")
            assert not feedback.query("#rubric")
            assert not feedback.query("#criterion-correctness")
            assert feedback.draft == draft and not feedback.graded
            assert held.key not in str(feedback.query_one("#worked-answer").render())
            assert held.lesson.rows("SELECT COUNT(*) FROM practice_attempts WHERE practice_item_id = ?", (item.id,)) == [(0,)]
            monkeypatch.setattr(feedback, "_grading_provider",
                                lambda: ("fake", SimpleNamespace(ready=True), held.lesson.fake))
            with mock.patch("learnloop.tui.screens.feedback.complete_attempt_with_ai_required", side_effect=TimeoutError):
                await feedback.auto_submit_ai()
            assert not feedback.graded and feedback.draft == draft
            assert not feedback.query("#expected-answer")
            with mock.patch("learnloop.tui.screens.feedback.complete_attempt_with_ai_required",
                            side_effect=commit_with_fake_grader):
                result = await feedback.auto_submit_ai()
            assert feedback.graded
            assert held.lesson.repository.fetch_practice_attempt(result.attempt_id)["submission_id"] == draft.submission_id
            assert held.key in str(feedback.query_one("#worked-answer").render())
            assert held.lesson.rows("SELECT COUNT(*) FROM practice_attempts WHERE practice_item_id = ?", (item.id,)) == [(1,)]

    asyncio.run(scenario())


def test_planted_candidates_and_prompt_exclude_live_held_item(held):
    from learnloop.diagnosis.offline_review.planted import candidate_items, scenario_request

    vault = held.lesson.vault()
    lo_id = vault.practice_items[held.item_id].learning_object_id
    assert held.item_id not in {item.id for item in candidate_items(vault, lo_id)}
    prompt, allowed = scenario_request(vault, "changed_cause", lo_id)
    assert held.item_id not in allowed and held.key not in prompt
    assert ORDINARY in allowed


def test_mid_call_timeout_is_retryable_without_self_grade(tmp_path, monkeypatch):
    held = make_held("opened", tmp_path, monkeypatch)
    ctx = sidecar(held.lesson)
    session = rpc(ctx, "start_session", {"energy": "medium"})["result"]["sessionId"]
    params = {"session_id": session, "practice_item_id": held.item_id, "submission_id": "retry-held",
              "answer_md": "My draft", "attempt_type": "independent_attempt", "hints_used": 0}
    with mock.patch("learnloop_sidecar.handlers.practice.ready_grading_provider",
                    return_value=("fake", SimpleNamespace(ready=True), object())), mock.patch(
                        "learnloop_sidecar.handlers.practice.complete_attempt_with_ai_required", side_effect=TimeoutError):
        response = rpc(ctx, "submit_attempt", params)
    assert code(response) == "grading_unavailable_held", response
    assert response["error"]["data"]["retryable"] is True
    assert held.lesson.rows("SELECT COUNT(*) FROM practice_attempts WHERE practice_item_id = ?", (held.item_id,)) == [(0,)]
    with mock.patch("learnloop_sidecar.handlers.practice.ready_grading_provider",
                    return_value=("fake", SimpleNamespace(ready=True), held.lesson.fake)), mock.patch(
                        "learnloop_sidecar.handlers.practice.complete_attempt_with_ai_required",
                        side_effect=commit_with_fake_grader):
        result = rpc(ctx, "submit_attempt", params)
    assert "result" in result, result
    assert held.lesson.rows("SELECT submission_id FROM practice_attempts WHERE practice_item_id = ?",
                            (held.item_id,)) == [("retry-held",)]


@pytest.mark.parametrize("judge", ["llm", "decider"])
def test_method_dispatch_rechecks_membership_after_selection(held, judge, monkeypatch):
    from learnloop.content.proposals import method_phrasing as phrasing

    vault = held.lesson.vault()
    item = vault.practice_items[held.item_id]
    # Selection predates the reservation; the actual dispatch still sees the live class.
    monkeypatch.setattr(phrasing, "candidate_items", lambda *args: [item])
    monkeypatch.setattr("learnloop.content.sources.exam_material.held_item", lambda *args: None)
    llm = RecordingModel()
    decider = SimpleNamespace(provider_name="openrouter_decider", model="fake",
                              settings=SimpleNamespace(price_per_million_input=0.02), decide=mock.Mock())
    # The loop's check preceded the reservation. The dispatch's refusal reads the real membership.
    from learnloop.tutor import tutor_qa
    from learnloop.content.sources.exam_material import held_items

    monkeypatch.setattr(tutor_qa, "held_item", lambda repository, item_id: held_items(repository).get(item_id))
    report = phrasing.run_method_phrasing(vault, judge=judge, propose=True,
                                        clients={"llm": llm, "decider": decider})
    assert not llm.prompts and not decider.decide.called
    assert report["failures"] == {"HeldForAssessment": 1}
    assert report["items"] == 0 and not report["repairs"] and not report["flagged"]


def test_planted_dispatch_rechecks_source_membership(held):
    from learnloop.diagnosis.offline_review.planted import request_planted_scenario
    from learnloop.tutor.tutor_qa import HeldForAssessment

    model = RecordingModel()
    with pytest.raises(HeldForAssessment):
        request_planted_scenario(model, "a prompt built before reservation", repository=held.lesson.repository,
                                 vault=held.lesson.vault(), item_ids={held.item_id, ORDINARY})
    assert model.prompts == []
