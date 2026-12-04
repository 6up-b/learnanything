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


def test_tui_keeps_a_held_draft_and_retries_automatic_grading_without_showing_the_key(tmp_path, monkeypatch):
    import asyncio

    from textual.app import App
    from textual.widgets import Button

    from learnloop.attempts.attempts import AttemptDraft
    from learnloop.content.sources.exam_material import HELD_GRADING_UNAVAILABLE
    from learnloop.scheduling.scheduler import ScheduledItem
    from learnloop.tui.screens.feedback import FeedbackScreen
    from learnloop.tui.state import TuiState
    from tests.tui_helpers import wait_for_feedback_result

    held = make_held("opened", tmp_path, monkeypatch)
    vault = held.lesson.vault()
    item = vault.practice_items[held.item_id]
    state = TuiState(vault.root, vault, held.lesson.repository)
    scheduled = ScheduledItem(item.id, item.learning_object_id, 1, {}, None, "short_answer", [])
    draft = AttemptDraft(practice_item_id=item.id, learner_answer_md="My kept draft", submission_id="tui-held")
    grader = {"ready": False}
    monkeypatch.setattr(FeedbackScreen, "_grading_provider", lambda self: (
        "fake", SimpleNamespace(ready=grader["ready"]), held.lesson.fake if grader["ready"] else None))

    def attempts() -> list:
        return held.lesson.rows("SELECT submission_id FROM practice_attempts WHERE practice_item_id = ?", (item.id,))

    def shown(feedback) -> str:
        return " ".join(str(widget.render()) for widget in feedback.query("*") if hasattr(widget, "render"))

    async def try_again(pilot, feedback, grading):
        # The learner's own door: the screen's button starts the grading worker; wait on that work.
        with mock.patch("learnloop.tui.screens.feedback.complete_attempt_with_ai_required", grading):
            feedback.query_one("#grade-button", Button).press()
            result = await wait_for_feedback_result(pilot, feedback, started=lambda: grading.called)
        assert grading.call_count == 1
        return result

    async def scenario():
        feedback = FeedbackScreen(state, scheduled, draft)
        app = App()
        async with app.run_test() as pilot:
            await app.push_screen(feedback)
            await pilot.pause()
            # No grader: no self-grade form, no key or rubric, the draft kept.
            for widget in ("#expected-answer", "#rubric", "#criterion-correctness", "#confidence-input"):
                assert not feedback.query(widget), widget
            assert str(feedback.query_one("#grade-button", Button).label) == "Try again"
            assert HELD_GRADING_UNAVAILABLE in str(feedback.query_one("#grading-status").render())
            assert held.key not in shown(feedback)
            assert feedback.draft == draft and not feedback.graded and attempts() == []
            # The grader times out mid-call: still no self-grade and nothing recorded.
            grader["ready"] = True
            assert await try_again(pilot, feedback, mock.Mock(side_effect=TimeoutError)) is None
            assert not feedback.graded and feedback.draft == draft and attempts() == []
            assert HELD_GRADING_UNAVAILABLE in str(feedback.query_one("#grading-status").render())
            assert held.key not in shown(feedback)
            # It answers: the same submission is graded once, and the key is still not on the screen.
            result = await try_again(pilot, feedback, mock.Mock(side_effect=commit_with_fake_grader))
            assert result is not None and feedback.graded
            assert attempts() == [(draft.submission_id,)]
            assert held.key not in str(feedback.query_one("#worked-answer").render())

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


def _released_exam_item(tmp_path, monkeypatch):
    """The exam item with its pool released (no hold), and a function that reserves it again (the hold begins)."""

    held = make_held("exam", tmp_path, monkeypatch)
    repository = held.lesson.repository
    [(goal_id,)] = held.lesson.rows("SELECT goal_id FROM exam_pool_items WHERE practice_item_id = ?", (held.item_id,))
    repository.release_exam_pool(goal_id)

    def reserve() -> None:
        repository.insert_exam_pool_items([{"id": "epi_again", "goal_id": goal_id, "practice_item_id": held.item_id,
                                            "reserved_at": "2026-11-01T00:00:00Z"}])

    return held, reserve


def test_method_phrasing_sends_nothing_of_an_item_held_after_selection(tmp_path, monkeypatch):
    from learnloop.content.proposals.method_phrasing import run_method_phrasing
    from learnloop.content.sources.exam_material import held_item

    held, reserve = _released_exam_item(tmp_path, monkeypatch)
    assert held_item(held.lesson.repository, held.item_id) is None
    llm = RecordingModel()
    polls = []

    def cancelled() -> bool:
        # The run polls before each item: the exam pool is reserved after the item was selected.
        if not polls:
            reserve()
        polls.append(1)
        return False

    report = run_method_phrasing(held.lesson.vault(), judge="llm", item_ids=[held.item_id], propose=True,
                                 cancelled=cancelled, clients={"llm": llm})
    assert polls and held_item(held.lesson.repository, held.item_id) == "exam"
    assert llm.prompts == []
    assert report["items"] == 0 and not report["repairs"] and not report["flagged"]


def test_the_rubric_writer_refuses_an_item_held_after_the_deciders_reading(tmp_path, monkeypatch):
    from learnloop.content.proposals.method_phrasing import run_method_phrasing

    held, reserve = _released_exam_item(tmp_path, monkeypatch)
    llm = RecordingModel()

    def decide(state, questions, *, purpose):
        # The Decider flags every criterion; the hold begins before the writer's call for the same item.
        reserve()
        return SimpleNamespace(answers={key: SimpleNamespace(choice="method", probabilities={"method": 0.99})
                                        for key in questions})

    decider = SimpleNamespace(provider_name="openrouter_decider", model="fake",
                              settings=SimpleNamespace(price_per_million_input=0.02), decide=mock.Mock(side_effect=decide))
    report = run_method_phrasing(held.lesson.vault(), judge="decider", item_ids=[held.item_id], propose=True,
                                 clients={"llm": llm, "decider": decider})
    assert decider.decide.called and llm.prompts == []
    assert report["items"] == 0 and not report["repairs"] and not report["flagged"]


def test_a_planted_prompt_is_refused_when_its_items_became_held_after_selection(held):
    from learnloop.diagnosis.offline_review.planted import PlantedCaseInvalid, refuse_held_candidates

    with pytest.raises(PlantedCaseInvalid, match=held.item_id):
        refuse_held_candidates(held.lesson.repository, {held.item_id, ORDINARY})
    refuse_held_candidates(held.lesson.repository, {ORDINARY})
