"""A paid grade outlives a failed publication at every grading door that names its submission, at the capture tag.

The learner's retry of the same submission recovers the grade the first try paid for and publishes it under its
original request: no second grading call, no integrity refusal. What the retry may change is not what was graded:
the sidecar stamps the submission's admission again on every try (telemetry), a client sends its later latency,
and the hint fold is refolded in the attempt's transaction. Recovery compares the submission's owner and the
grading inputs (item, answer, contract, the stuck rule) and keeps the first admission stamp.
"""

from __future__ import annotations

import sqlite3

import pytest

import learnloop_sidecar.handlers  # noqa: F401 - registers the RPCs
from learnloop.algorithm_versions import LATEST_ALGORITHM_VERSION

from tests.reader_workbench_rw2a_helpers import _context, _open, _step, _vault, grader  # noqa: F401
from tests.router_r2a_serving_helpers import _call


@pytest.fixture
def publication_fails_once(monkeypatch):
    """The grade's publication raises once, after the paid call and its checkpoint (a rollback)."""

    from learnloop.attempts import input_capture

    original = input_capture.publish
    state = {"left": 1}

    def publish(*args, **kwargs):
        if state["left"]:
            state["left"] -= 1
            raise RuntimeError("publication interrupted")
        return original(*args, **kwargs)

    monkeypatch.setattr(input_capture, "publish", publish)
    return state


def _attempts(sqlite_path) -> int:
    with sqlite3.connect(sqlite_path) as connection:
        return connection.execute("SELECT count(*) FROM practice_attempts").fetchone()[0]


def _checkpoint(sqlite_path, submission_id):
    from learnloop.db.repositories import Repository

    return Repository(sqlite_path).model_checkpoint(f"captured-live-grade:{submission_id}")["result"]


def _grading_calls(client) -> list[str]:
    return [call for call in client.calls if "grad" in call]


def test_a_phone_retry_after_a_failed_publication_recovers_the_paid_grade(tmp_path, monkeypatch,
                                                                         publication_fails_once):
    pytest.importorskip("starlette")
    from tests.followup_serve_helpers import LIVE_ITEM
    from tests.mobile_v3_probes_helpers import PHONE, _world
    from tests.mobile_v3_probes_helpers import _call as _call_as

    world = _world(tmp_path, monkeypatch, version=LATEST_ALGORITHM_VERSION)
    params = {"sessionId": world.session, "practiceItemId": LIVE_ITEM, "answerMd": "A = U Sigma V wrong",
              "attemptType": "independent_attempt", "latencySeconds": 60, "submissionId": "phone-retry-1"}
    before = _attempts(world.paths.sqlite_path)
    with pytest.raises(Exception, match="publication interrupted"):
        _call_as(world.ctx, "submit_attempt", params, PHONE)
    paid = list(_grading_calls(world.client))
    assert paid and _attempts(world.paths.sqlite_path) == before
    admitted = _checkpoint(world.paths.sqlite_path, "phone-retry-1")["admitted_at"]
    assert admitted is not None  # the sidecar stamped this submission's admission (telemetry is on by default)
    # The phone's retry: the same submission, sent a little later (its latency moved on).
    result = _call_as(world.ctx, "submit_attempt", {**params, "latencySeconds": 75}, PHONE)
    assert result["attemptId"]
    assert _grading_calls(world.client) == paid
    assert _attempts(world.paths.sqlite_path) == before + 1
    # The retry stamped its admission again; the paid grade keeps the first one, separately.
    assert _checkpoint(world.paths.sqlite_path, "phone-retry-1")["admitted_at"] == admitted


def test_a_workbench_retry_after_a_failed_publication_recovers_the_paid_grade(tmp_path, grader,
                                                                             publication_fails_once):
    paths, _repository = _vault(tmp_path)
    ctx = _context(paths.root)
    problem = _open(ctx, entry="check_me")
    _step(ctx, problem["sessionId"], "a", bodyMd="A = U Sigma V^T")
    before = _attempts(paths.sqlite_path)
    with pytest.raises(Exception, match="publication interrupted"):
        _call(ctx, "workbench.submit", {"sessionId": problem["sessionId"]})
    paid = list(_grading_calls(grader))
    assert paid and _attempts(paths.sqlite_path) == before
    payload = _call(ctx, "workbench.submit", {"sessionId": problem["sessionId"]})
    assert payload["attempt"]["attemptId"]
    assert _grading_calls(grader) == paid
    assert _attempts(paths.sqlite_path) == before + 1
