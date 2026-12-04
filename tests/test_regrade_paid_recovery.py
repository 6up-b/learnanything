"""A regrade's paid answer survives an interrupted publication at the capture tag.

The answer belongs to the regrade of one attempt from one grading epoch: retrying that regrade reuses the paid
run and its original request capture instead of paying again. Once a regrade publishes, the epoch moves on, so a
later regrade is a new request; a request whose prompt changed meanwhile is refused, never re-certified.
"""

from __future__ import annotations

import pytest

from learnloop.algorithm_versions import DIAGNOSIS_INPUT_CAPTURE_ALGORITHM_VERSION as TAG
from learnloop.attempts import regrade
from learnloop.attempts.regrade import regrade_attempt
from learnloop.clock import FrozenClock
from learnloop.db.stores import input_captures
from tests.diagnosis_input_provenance_helpers import ProvenanceFake
from tests.split_live_helpers import ReadyRuntime, at, split_vault, submit


def _regrade(vault, repository, attempt_id, client, when):
    return regrade_attempt(vault, repository, repository.fetch_practice_attempt(attempt_id), runtime=ReadyRuntime(),
                           client=client, grading_source="ai", clock=FrozenClock(when))


def _requests(repository, attempt_id):
    with repository.connection() as connection:
        return connection.execute("SELECT count(*) FROM diagnosis_input_captures WHERE purpose = 'grading_request' "
                                  "AND owner_id = ?", (attempt_id,)).fetchone()[0]


def _grading_rows(repository):
    with repository.connection() as connection:
        return connection.execute("SELECT capture_id FROM text_write_provenance WHERE kind = 'grading' "
                                  "ORDER BY created_at, id").fetchall()


def test_a_retried_regrade_reuses_its_paid_run_and_request_capture(tmp_path, monkeypatch):
    _, vault, repository = split_vault(tmp_path, seed=False, version=TAG)
    client = ProvenanceFake()
    result = submit(vault, repository, client, when=at(1), pipeline=False)
    original = regrade._publish_regrade

    def interrupted(*args, **kwargs):
        raise RuntimeError("publication interrupted")

    monkeypatch.setattr(regrade, "_publish_regrade", interrupted)
    with pytest.raises(RuntimeError, match="publication interrupted"):
        _regrade(vault, repository, result.attempt_id, client, at(2))
    paid = list(client.calls)
    captured = _requests(repository, result.attempt_id)
    assert len(_grading_rows(repository)) == 1
    monkeypatch.setattr(regrade, "_publish_regrade", original)
    _regrade(vault, repository, result.attempt_id, client, at(3))
    assert client.calls == paid
    rows = _grading_rows(repository)
    assert len(rows) == 2
    with repository.connection() as connection:
        published = input_captures.require(connection, rows[1][0])
    assert published.record.complete
    # The retry captured no new request: it published the paid one.
    assert _requests(repository, result.attempt_id) == captured

    # The epoch moved on: a further regrade is a new request and pays again.
    _regrade(vault, repository, result.attempt_id, client, at(4))
    assert len(client.calls) > len(paid)
    assert len(_grading_rows(repository)) == 3
