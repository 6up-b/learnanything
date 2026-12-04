"""A grade the validator refuses does not hold its submission at the capture tag (through the TUI's door).

A schema-valid grade can still fail the grade's own validation (a criterion graded twice, a dangling repaired
trace). The paid response is retained before it is validated; once validation refuses it, it is kept as evidence
(``rejected``) and never restored. The call fails as it failed before the tag, and the same submission's retry asks
again under a new request with its own capture, then publishes that one.
"""

from __future__ import annotations

import asyncio

import pytest

from learnloop.algorithm_versions import DIAGNOSIS_INPUT_CAPTURE_ALGORITHM_VERSION as TAG
from tests.paid_result_helpers import RejectedThenValid, paid_rows, published_request
from tests.split_live_helpers import ReadyRuntime, split_vault


def test_a_tui_retry_after_a_rejected_grade_asks_again_under_its_own_capture_and_publishes(tmp_path, monkeypatch):
    pytest.importorskip("textual")  # the TUI needs the optional `tui` extra
    from learnloop.tui.app import LearnLoopApp
    from learnloop.tui.screens.feedback import FeedbackScreen
    from learnloop.tui.screens.practice import PracticeScreen
    from tests.helpers import begin_session

    paths, _vault, repository = split_vault(tmp_path, version=TAG)
    client = RejectedThenValid()
    from learnloop.tui.screens import feedback

    monkeypatch.setattr(feedback, "ready_client_for_task", lambda *_a, **_k: ("fake", ReadyRuntime(), client))
    before, requests_before = _attempts(repository), _requests(repository)

    async def scenario():
        app = LearnLoopApp(paths.root)
        async with app.run_test() as pilot:
            await pilot.pause()
            today = await begin_session(app, pilot)
            await today.open_practice()
            await pilot.pause()
            practice = app.screen
            assert isinstance(practice, PracticeScreen)
            practice.set_answer("A = U Sigma V, with V not transposed")
            feedback = await practice.open_feedback()
            await app.workers.wait_for_complete()
            await pilot.pause()
            assert isinstance(feedback, FeedbackScreen) and not feedback.graded
            assert "AI grading failed" in str(feedback.query_one("#grading-status").render())
            # The learner retries the same submission from the same screen.
            result = await feedback.auto_submit_ai()
            await pilot.pause()
            return feedback.draft.submission_id, result

    submission_id, result = asyncio.run(scenario())
    assert result is not None and client.blind_grades == 2
    assert _attempts(repository) == before + 1
    # Each try was its own request with its own capture: the refused one is kept as evidence, and the grade
    # published is the retry's.
    requests = _requests(repository) - requests_before
    rejected, kept = paid_rows(paths.sqlite_path, "practice_submit")
    assert (rejected["state"], kept["state"]) == ("rejected", "published")
    assert {rejected["binding"]["request_id"], kept["binding"]["request_id"]} == requests
    assert rejected["operation"] == kept["operation"] == submission_id
    assert published_request(paths.sqlite_path, result.attempt_id) == kept["binding"]["request_id"]


def _attempts(repository) -> int:
    with repository.connection() as connection:
        return connection.execute("SELECT count(*) FROM practice_attempts").fetchone()[0]


def _requests(repository) -> set[str]:
    with repository.connection() as connection:
        return {row[0] for row in connection.execute(
            "SELECT owner_revision FROM diagnosis_input_captures WHERE purpose = 'grading_request'")}
