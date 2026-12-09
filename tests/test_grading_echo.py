"""A grade that names another question than the one asked about (UX audit part 4, UX-141).

The blind grader echoes the attempt's and the question's ids. A grade whose echo differs is refused, because it may
describe something else; in returner-r4 the cause was a one-character copying slip, and the learner saw "Grading
practice_item_id … does not match …". Now the grader is asked once more, as a new request (the learner's own second
Submit would have been the same request); a second slip is refused in plain words, retryable, and no third request is
paid for. "Once" is per Submit the learner makes; with several grading samples per answer nothing is asked again
(that would re-run every sample). A miscopied id is never covered by a self-grade either. The model's request is the
one every grade sends: nothing about it changes.
"""

from __future__ import annotations

from types import SimpleNamespace
from unittest import mock

import pytest

from learnloop.algorithm_versions import DIAGNOSIS_INPUT_CAPTURE_ALGORITHM_VERSION as TAG
from learnloop.attempts import attempts
from learnloop.attempts.attempts import AttemptValidationError
from learnloop.clock import FrozenClock
from tests.paid_result_helpers import MiscopiedIdFake, attempt_row, count, paid_rows
from tests.split_live_helpers import ReadyRuntime, at, split_vault

ITEM = "pi_svd_compute_001"


def _draft(submission="echo-slip"):
    return attempts.AttemptDraft(practice_item_id=ITEM, learner_answer_md="A = U Sigma V wrong",
                                 submission_id=submission, latency_seconds=60, active_seconds=30)


def _required(vault, repository, client):
    return attempts.complete_attempt_with_ai_required(vault, repository, _draft(), runtime=ReadyRuntime(),
                                                       ai_client=client, clock=FrozenClock(at(1)))


def test_a_grade_that_miscopies_the_question_s_id_is_asked_for_once_more_and_the_second_is_kept(tmp_path):
    paths, vault, repository = split_vault(tmp_path, seed=False, version=TAG)
    client = MiscopiedIdFake(slips=1)
    result = _required(vault, repository, client)
    assert client.blind_grades == 2
    row = attempt_row(paths.sqlite_path, result.attempt_id)
    assert row["practice_item_id"] == ITEM and row["submission_id"] == "echo-slip"
    # The refused grade is kept as evidence (never restored); the second request's grade is the published one.
    assert [stored["state"] for stored in paid_rows(paths.sqlite_path, "practice_submit")] == ["rejected", "published"]
    with repository.connection() as connection:
        runs = connection.execute("SELECT status FROM agent_runs WHERE purpose = 'grading' ORDER BY started_at, id")
        assert sorted(status for (status,) in runs) == ["completed", "failed"]


def test_the_fallback_door_asks_once_more_before_it_falls_back_to_the_self_grade(tmp_path):
    paths, vault, repository = split_vault(tmp_path, seed=False, version=TAG)
    client = MiscopiedIdFake(slips=1)
    result = attempts.complete_attempt_with_ai_fallback(
        vault, repository, _draft(), attempts.SelfGradeInput(criterion_points={}, confidence=3),
        runtime=ReadyRuntime(), ai_client=client, clock=FrozenClock(at(1)))
    assert client.blind_grades == 2 and result.grading_source == "ai"


def test_the_fallback_door_records_nothing_after_two_miscopied_ids_even_with_a_self_grade(tmp_path):
    paths, vault, repository = split_vault(tmp_path, seed=False, version=TAG)
    client = MiscopiedIdFake(slips=5)
    with pytest.raises(AttemptValidationError) as refused:
        attempts.complete_attempt_with_ai_fallback(
            vault, repository, _draft(), attempts.SelfGradeInput(criterion_points={}, confidence=3),
            runtime=ReadyRuntime(), ai_client=client, clock=FrozenClock(at(1)))
    assert client.blind_grades == 2 and attempts.grade_output_refused(refused.value)
    assert count(paths.sqlite_path, "practice_attempts") == 0


@pytest.mark.parametrize("door", ["required", "fallback"])
def test_with_several_samples_per_answer_a_miscopied_id_is_refused_without_asking_again(tmp_path, door):
    # Asking again would re-run every sample: the refusal stands and the learner sends the answer again.
    paths, vault, repository = split_vault(tmp_path, seed=False, version=TAG,
                                           config="[diagnostic_augmentation]\nsample_count = 3\n")
    client = MiscopiedIdFake(slips=3)
    with pytest.raises(AttemptValidationError) as refused:
        if door == "required":
            _required(vault, repository, client)
        else:
            attempts.complete_attempt_with_ai_fallback(
                vault, repository, _draft(), attempts.SelfGradeInput(criterion_points={}, confidence=3),
                runtime=ReadyRuntime(), ai_client=client, clock=FrozenClock(at(1)))
    assert client.blind_grades == 3 and attempts.grade_output_refused(refused.value)
    assert count(paths.sqlite_path, "practice_attempts") == 0


def test_a_second_miscopied_id_is_refused_and_no_third_request_is_paid_for(tmp_path):
    paths, vault, repository = split_vault(tmp_path, seed=False, version=TAG)
    client = MiscopiedIdFake(slips=5)
    with pytest.raises(AttemptValidationError) as refused:
        _required(vault, repository, client)
    assert client.blind_grades == 2
    assert attempts.misechoed(refused.value) and attempts.grade_output_refused(refused.value)
    assert count(paths.sqlite_path, "practice_attempts") == 0
    # Any other refusal of the grade's content is not asked again.
    assert not attempts.misechoed(AttemptValidationError("Duplicate rubric criterion c1"))


def test_the_learner_sees_a_plain_retryable_refusal_with_no_ids(tmp_path):
    from learnloop.attempts.grading import GradingEchoMismatch
    from learnloop_sidecar.context import SidecarContext
    from learnloop_sidecar.errors import SidecarError
    from learnloop_sidecar.handlers import practice
    from tests.hint_telemetry_helpers import ITEM as BASIC_ITEM, _call, _vault

    paths = _vault(tmp_path)
    ctx = SidecarContext()
    ctx.load(paths.root)
    session = _call(ctx, "start_session", {"energy": "medium"})["sessionId"]
    slip = AttemptValidationError(f"Grading practice_item_id {BASIC_ITEM}x does not match {BASIC_ITEM}")
    slip.__cause__ = GradingEchoMismatch(str(slip))
    with mock.patch.object(practice, "ready_grading_provider",
                           return_value=("fake", SimpleNamespace(ready=True), object())), \
            mock.patch.object(practice, "complete_attempt_with_ai_required", side_effect=slip):
        with pytest.raises(SidecarError) as refused:
            _call(ctx, "submit_attempt", {"sessionId": session, "practiceItemId": BASIC_ITEM,
                                          "answerMd": "A = U Sigma V^T.", "attemptType": "independent_attempt",
                                          "hintsUsed": 0, "submissionId": "k1"})
    error = refused.value
    assert error.code == "grade_not_usable" and error.retryable is True
    assert BASIC_ITEM not in error.message and "practice_item_id" not in error.message
    assert error.message == ("The grade for this answer couldn't be read, so nothing was recorded. "
                             "Your answer is kept: try again.")
    assert count(paths.sqlite_path, "practice_attempts") == 0
