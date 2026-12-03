"""The actual grading input is bound to its request and committed epoch."""

import json

from learnloop.db.stores import input_captures
from learnloop import input_capture as capture
from tests.diagnosis_input_provenance_helpers import ProvenanceFake
from tests.split_live_helpers import at, split_vault, submit


def test_blind_grade_capture_precedes_send_and_binds_epoch(tmp_path, monkeypatch):
    _, vault, repository = split_vault(tmp_path, seed=False)
    monkeypatch.setattr(capture, "enabled", lambda vault: True)
    sent = []

    class Grader(ProvenanceFake):
        def _blind_grading(self, request, context):
            with repository.connection() as connection:
                rows = connection.execute("SELECT id FROM diagnosis_input_captures WHERE purpose = 'grading_request'").fetchall()
                assert len(rows) == 2
                frozen = [input_captures.require(connection, row[0]) for row in rows]
                assert all(json.loads(row.rendering_json)["request"]["sha256"] == input_captures.digest(request.prompt)
                           for row in frozen)
                assert all(row.owner_id == context["attempt_id"] for row in frozen)
                assert all(not row.record.inputs.answers for row in frozen)
                sent.extend(row.id for row in frozen)
            assert "diagnostic_history" not in context
            return super()._blind_grading(request, context)

    result = submit(vault, repository, Grader(), when=at(1), pipeline=False)
    with repository.connection() as connection:
        row = connection.execute("SELECT capture_id FROM text_write_provenance WHERE kind = 'grading'").fetchone()
        frozen = input_captures.require(connection, row[0])
        binding = json.loads(frozen.cutoff_json)
        assert binding["epoch"] == "revision:0"
        assert frozen.owner_id == result.attempt_id
        assert binding["request_capture_id"] in sent
        assert binding["request_id"] == frozen.owner_revision
        assert frozen.record.inputs.answers[result.attempt_id] == (binding["contract_version_id"],)


def test_predecessor_grade_has_no_captures(tmp_path, monkeypatch):
    _, vault, repository = split_vault(tmp_path, seed=False)
    from learnloop import input_capture

    def forbidden(*args, **kwargs):
        raise AssertionError("predecessor capture")

    monkeypatch.setattr(input_capture, "capture_context", forbidden)
    submit(vault, repository, ProvenanceFake(), when=at(1), pipeline=False)
    with repository.connection() as connection:
        assert connection.execute("SELECT count(*) FROM diagnosis_input_captures").fetchone()[0] == 0
        assert connection.execute("SELECT capture_id FROM text_write_provenance WHERE kind = 'grading'").fetchone()[0] is None


def test_regrade_binds_new_request_to_new_epoch(tmp_path, monkeypatch):
    from learnloop.attempts.regrade import regrade_attempt
    from learnloop.clock import FrozenClock
    from tests.split_live_helpers import ReadyRuntime

    _, vault, repository = split_vault(tmp_path, seed=False)
    monkeypatch.setattr(capture, "enabled", lambda vault: True)
    client = ProvenanceFake()
    result = submit(vault, repository, client, when=at(1), pipeline=False)
    with repository.connection() as connection:
        old = connection.execute("SELECT capture_id FROM text_write_provenance WHERE kind = 'grading'").fetchone()[0]
    regrade_attempt(vault, repository, repository.fetch_practice_attempt(result.attempt_id), runtime=ReadyRuntime(),
                    client=client, grading_source="ai", clock=FrozenClock(at(2)))
    with repository.connection() as connection:
        rows = connection.execute("SELECT capture_id FROM text_write_provenance WHERE kind = 'grading' ORDER BY created_at, id").fetchall()
        assert len(rows) == 2
        assert rows[0][0] == old
        frozen = input_captures.require(connection, rows[1][0])
        assert json.loads(frozen.cutoff_json)["epoch"] == "revision:1"
        assert frozen.owner_revision != input_captures.require(connection, old).owner_revision
        assert frozen.record.complete
