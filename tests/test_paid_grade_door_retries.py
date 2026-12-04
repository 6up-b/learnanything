"""A paid grade outlives a failed publication at every practice door that names its submission, at the capture tag.

The learner's retry of the same submission, whose grading request is unchanged, publishes the grade the first try
paid for under its original request: no second grading call. What the retry may change is not what was graded: the
sidecar stamps the admission again on every try, a client sends its later latency, and the hint fold is refolded in
the attempt's transaction. The attempt publishes the FIRST admission's latency, active time and stamp, as the
uninterrupted submit would have (the refold alone is taken again, on purpose). The tests read the published rows.
"""

from __future__ import annotations

import pytest

import learnloop_sidecar.handlers  # noqa: F401 - registers the RPCs
from learnloop.algorithm_versions import LATEST_ALGORITHM_VERSION

from tests.paid_result_helpers import attempt_row, count, fails_once, paid_rows, published_request
from tests.reader_workbench_rw2a_helpers import _context, _open, _step, _vault, grader  # noqa: F401
from tests.router_r2a_serving_helpers import _call


@pytest.fixture
def publication_fails_once(monkeypatch):
    """The grade's publication raises once, after the paid call was kept (its transaction rolls back)."""

    from learnloop.attempts import input_capture

    return fails_once(monkeypatch, input_capture, "publish")


def _attempts(sqlite_path) -> int:
    return count(sqlite_path, "practice_attempts")


def _grading_calls(client) -> list[str]:
    return [call for call in client.calls if "grad" in call]


def _only_published(sqlite_path) -> dict:
    (kept,) = paid_rows(sqlite_path, "practice_submit")
    assert kept["state"] == "published"
    return kept


def test_a_phone_retry_after_a_failed_publication_recovers_the_paid_grade(tmp_path, monkeypatch,
                                                                         publication_fails_once):
    pytest.importorskip("starlette")
    from tests.followup_serve_helpers import LIVE_ITEM
    from tests.mobile_v3_probes_helpers import PHONE, _world
    from tests.mobile_v3_probes_helpers import _call as _call_as

    world = _world(tmp_path, monkeypatch, version=LATEST_ALGORITHM_VERSION)
    params = {"sessionId": world.session, "practiceItemId": LIVE_ITEM, "answerMd": "A = U Sigma V wrong",
              "attemptType": "independent_attempt", "latencySeconds": 60, "activeSeconds": 45,
              "submissionId": "phone-retry-1"}
    before = _attempts(world.paths.sqlite_path)
    with pytest.raises(Exception, match="publication interrupted"):
        _call_as(world.ctx, "submit_attempt", params, PHONE)
    paid = list(_grading_calls(world.client))
    assert paid and _attempts(world.paths.sqlite_path) == before
    (kept,) = paid_rows(world.paths.sqlite_path, "practice_submit")
    admitted = kept["admission"]["submitted_at"]
    assert admitted is not None  # the sidecar stamped this submission's admission (telemetry is on by default)
    # The phone's retry: the same submission, sent a little later (its latency and active time moved on).
    result = _call_as(world.ctx, "submit_attempt", {**params, "latencySeconds": 75, "activeSeconds": 50}, PHONE)
    assert result["attemptId"]
    assert _grading_calls(world.client) == paid
    assert _attempts(world.paths.sqlite_path) == before + 1
    # The published attempt carries the first admission's timing, not the retry's.
    row = attempt_row(world.paths.sqlite_path, result["attemptId"])
    assert (row["latency_seconds"], row["active_seconds"]) == (60, 45)
    assert published_request(world.paths.sqlite_path, result["attemptId"]) == kept["binding"]["request_id"]
    assert _only_published(world.paths.sqlite_path)["admission"]["submitted_at"] == admitted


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
    (kept,) = paid_rows(paths.sqlite_path, "practice_submit")
    payload = _call(ctx, "workbench.submit", {"sessionId": problem["sessionId"]})
    assert payload["attempt"]["attemptId"]
    assert _grading_calls(grader) == paid
    assert _attempts(paths.sqlite_path) == before + 1
    assert published_request(paths.sqlite_path, payload["attempt"]["attemptId"]) == kept["binding"]["request_id"]
    assert _only_published(paths.sqlite_path)["binding"] == kept["binding"]


def test_a_failed_cli_attempt_names_its_submission_and_resuming_it_records_the_paid_grade(tmp_path, monkeypatch,
                                                                                         publication_fails_once):
    """`learnloop attempt` names no submission of its own: at the tag the command makes one, keeps the paid grade
    under it, and when recording fails says how to resume; the resumed command records that grade."""

    import json

    from typer.testing import CliRunner

    from learnloop.cli import runtime
    from learnloop.algorithm_versions import DIAGNOSIS_INPUT_CAPTURE_ALGORITHM_VERSION as TAG
    from learnloop.cli.app import app
    from tests.diagnosis_input_provenance_helpers import ProvenanceFake
    from tests.split_live_helpers import ReadyRuntime, split_vault

    paths, _vault, _repository = split_vault(tmp_path, version=TAG)
    client = ProvenanceFake()
    monkeypatch.setattr(runtime, "ready_client_for_task", lambda *_a, **_k: ("fake", ReadyRuntime(), client))
    args = ["attempt", "pi_svd_compute_001", "--answer", "A = U Sigma V", "--criterion-points", "setup=0,result=0",
            "--json", "--no-diagnose", "--vault", str(paths.root)]
    before = _attempts(paths.sqlite_path)
    first = CliRunner().invoke(app, args)
    assert first.exit_code != 0 and "publication interrupted" in str(first.exception)
    kept = json.loads(first.output)
    assert kept["status"] == "paid_grade_kept" and kept["submission_id"].startswith("cli:")
    paid = list(_grading_calls(client))
    assert paid and _attempts(paths.sqlite_path) == before
    (paid_row,) = paid_rows(paths.sqlite_path, "practice_submit")
    assert paid_row["operation"] == kept["submission_id"]
    resumed = CliRunner().invoke(app, [*args, "--submission-id", kept["submission_id"]])
    assert resumed.exit_code == 0, resumed.output
    assert _grading_calls(client) == paid
    assert _attempts(paths.sqlite_path) == before + 1
    attempt_id = json.loads(resumed.output)["attempt"]["attempt_id"]
    assert published_request(paths.sqlite_path, attempt_id) == paid_row["binding"]["request_id"]
    assert _only_published(paths.sqlite_path)["binding"] == paid_row["binding"]
