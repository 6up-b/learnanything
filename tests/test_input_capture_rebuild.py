"""A missing recorded capture is an integrity gap, never a rebuild input to invent."""

import sqlite3

import pytest

from learnloop.db.stores import input_captures
from learnloop.db.stores.write_provenance import WriteRecord, record_text_write
from learnloop.substrate.rebuild_orchestrator import rebuild_all_derived_state
from tests.split_live_helpers import split_vault


def test_rebuild_reports_missing_capture_before_projection_writes(tmp_path):
    paths, vault, repository = split_vault(tmp_path, seed=False)
    capture = input_captures.Capture.build(
        owner_kind="diagnosis_job", owner_id="job", owner_revision="request", purpose="diagnosis",
        basis="captured_at_context_build", algorithm_version="synthetic", builder_version="builder-v1",
        prompt_version="prompt-v1", cutoff={}, fragments=[], dependencies={"nodes": [], "edges": []},
        record=WriteRecord(), rendering={"request": {"payload_state": "missing"}},
    )
    with repository.atomic(), repository.connection() as connection:
        input_captures.insert(connection, capture, recorded_at="now")
        record_text_write(connection, kind="diagnosis", record_id="recorded-output", text="summary", writer="fake",
                          record=WriteRecord(), capture_id=capture.id)
    # Corruption simulation is deliberately outside the production append-only write doors.
    with sqlite3.connect(paths.sqlite_path) as connection:
        connection.execute("DROP TRIGGER diagnosis_input_captures_no_delete")
        connection.execute("DELETE FROM diagnosis_input_captures")
        connection.execute("CREATE TRIGGER refuse_capture_repair BEFORE INSERT ON diagnosis_input_captures "
                           "BEGIN SELECT RAISE(ABORT, 'rebuild wrote raw inputs'); END")
        connection.execute("CREATE TRIGGER refuse_output_repair BEFORE INSERT ON text_write_provenance "
                           "BEGIN SELECT RAISE(ABORT, 'rebuild wrote raw provenance'); END")
        before = list(connection.execute("SELECT * FROM derived_state_rebuilds"))
    with pytest.raises(input_captures.CaptureIntegrityError, match="live repair"):
        rebuild_all_derived_state(vault, repository)
    with sqlite3.connect(paths.sqlite_path) as connection:
        assert list(connection.execute("SELECT * FROM derived_state_rebuilds")) == before
        assert connection.execute("SELECT count(*) FROM diagnosis_input_captures").fetchone()[0] == 0


def test_live_diagnosis_rebuild_preserves_authoritative_provenance_twice(tmp_path, monkeypatch):
    from learnloop.diagnosis.split import diagnoser
    from tests.diagnosis_input_provenance_helpers import ProvenanceFake, SVD_RIGHT, SVD_WRONG
    from tests.diagnosis_split_helpers import at
    from tests.split_live_helpers import drain_jobs, submit

    paths, vault, repository = split_vault(tmp_path, seed=False)
    client = ProvenanceFake()
    submit(vault, repository, client, answer=SVD_WRONG, when=at(1))
    drain_jobs(vault, repository, client)
    submit(vault, repository, client, answer=SVD_RIGHT, when=at(2))
    tables = ("diagnosis_input_captures", "text_write_provenance", "attempt_diagnoses", "causal_hypotheses")

    def snapshot():
        with sqlite3.connect(paths.sqlite_path) as connection:
            return {table: list(connection.execute(f"SELECT * FROM {table} ORDER BY rowid")) for table in tables}

    def refuse(*args, **kwargs):
        raise AssertionError("a rebuild called a model")

    monkeypatch.setattr(diagnoser, "run_diagnosis", refuse)
    before = snapshot()
    assert before["attempt_diagnoses"] and before["text_write_provenance"] and before["causal_hypotheses"]
    with sqlite3.connect(paths.sqlite_path) as connection:
        for table in tables:
            connection.execute(f"CREATE TRIGGER reject_rebuild_insert_{table} BEFORE INSERT ON {table} "
                               "BEGIN SELECT RAISE(ABORT, 'ordinary rebuild appended raw provenance'); END")
    rebuild_all_derived_state(vault, repository)
    assert snapshot() == before
    rebuild_all_derived_state(vault, repository)
    assert snapshot() == before
