"""A grade the validator rejects does not hold its submission at the capture tag.

A schema-valid grade can still fail the grade's own validation (a criterion graded twice, a dangling repaired
trace). The paid response is retained before it is validated (so a failed publication can recover it); once
validation rejects it, it is kept as evidence and released from the submission. The call fails as it failed before
the tag, and the same submission's retry asks again under a new request with its own capture, then publishes.
Before, the rejected response was restored and rejected on every retry of that submission, for good.
"""

from __future__ import annotations

import asyncio

import pytest

from learnloop.algorithm_versions import DIAGNOSIS_INPUT_CAPTURE_ALGORITHM_VERSION as TAG
from tests.diagnosis_input_provenance_helpers import ProvenanceFake
from tests.split_live_helpers import ReadyRuntime, split_vault


class RejectedThenValid(ProvenanceFake):
    """The first blind grade grades one criterion twice (schema-valid, rejected by validation); later ones are
    the ordinary fake's."""

    def __init__(self, **kwargs) -> None:
        super().__init__(**kwargs)
        self.blind_grades = 0

    def _blind_grading(self, request, context):
        self.blind_grades += 1
        proposal = super()._blind_grading(request, context)
        if self.blind_grades > 1:
            return proposal
        twice = [*proposal.criterion_evidence, proposal.criterion_evidence[0]]
        return proposal.model_copy(update={"criterion_evidence": twice})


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
    # Each try was its own request with its own capture: the rejected one is kept as evidence, under its request,
    # and the grade published is the retry's.
    requests = _requests(repository) - requests_before
    rejected = [key.split(":", 1)[1] for key, _purpose in _checkpoints(repository)
                if key.startswith("captured-live-grade-rejected:")]
    retained = repository.model_checkpoint(f"captured-live-grade:{submission_id}")["result"]
    assert len(requests) == 2 and set(rejected) | {retained["captured"]["request_id"]} == requests
    with repository.connection() as connection:
        (published,) = connection.execute(
            "SELECT json_extract(cutoff_json, '$.request_id') FROM diagnosis_input_captures "
            "WHERE purpose = 'grading_publication' AND owner_id = ?", (result.attempt_id,)).fetchone()
    assert published == retained["captured"]["request_id"] and published not in rejected


def _attempts(repository) -> int:
    with repository.connection() as connection:
        return connection.execute("SELECT count(*) FROM practice_attempts").fetchone()[0]


def _requests(repository) -> set[str]:
    with repository.connection() as connection:
        return {row[0] for row in connection.execute(
            "SELECT owner_revision FROM diagnosis_input_captures WHERE purpose = 'grading_request'")}


def _checkpoints(repository):
    with repository.connection() as connection:
        return connection.execute("SELECT cache_key, purpose FROM model_work_checkpoints ORDER BY cache_key").fetchall()
