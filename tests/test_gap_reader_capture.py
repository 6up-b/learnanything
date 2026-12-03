"""The real gap worker retains the capture belonging to a checkpointed reading."""

import json

import pytest
import yaml

from learnloop.db.stores import input_captures
from learnloop.diagnosis.text_gaps import capture, pipeline
from learnloop.diagnosis.text_gaps.jobs import enqueue, process_next_gap_job
from learnloop.diagnosis.text_gaps.judges import reader_prompt
from learnloop.diagnosis.text_gaps.sources import stuck_answer_text
from learnloop.vault.loader import load_vault

from tests.helpers import set_config_switch
from tests.learner_text_gaps_review_helpers import (
    BELIEF, _StuckSource, _at, _clients, _gaps, _jobs, _vault,
)
from tests.text_gap_fakes import GapLLMFake


@pytest.mark.parametrize("tier1", [False, True])
def test_checkpointed_reading_reuses_capture_after_title_changes(tmp_path, monkeypatch, tier1):
    root, repository = _vault(tmp_path)
    # Exercise the prepared adapter before the successor can be installed.
    monkeypatch.setattr(capture, "enabled", lambda vault: True)
    set_config_switch(root, "decider_routes.learner_gap_kind", tier1)
    from learnloop.diagnosis.text_gaps import tier1 as tier1_route

    route_calls = []
    original_kind = tier1_route.decide_kind

    def traced_kind(*args, **kwargs):
        route_calls.append(True)
        return original_kind(*args, **kwargs)

    monkeypatch.setattr(tier1_route, "decide_kind", traced_kind)
    source = _StuckSource(stuck=True)
    enqueue(repository, source_kind="stuck_answer", source_id="stuck")
    text = stuck_answer_text(load_vault(root), repository, "stuck", source)
    expected = reader_prompt(text)
    sent = []

    class Reader(GapLLMFake):
        def complete(self, request):
            if request.purpose == "learner_gap_reading":
                with repository.connection() as connection:
                    rows = connection.execute("SELECT id FROM diagnosis_input_captures").fetchall()
                    assert len(rows) == 1
                    frozen = input_captures.require(connection, rows[0][0])
                assert json.loads(frozen.rendering_json)["request"]["sha256"] == input_captures.digest(request.prompt)
                sent.append(request.prompt)
            return super().complete(request)

    reader = Reader(reading=BELIEF)
    original_log = pipeline._log

    def fail_publication(*args, **kwargs):
        raise RuntimeError("publication interrupted")

    monkeypatch.setattr(pipeline, "_log", fail_publication)
    first = process_next_gap_job(root, repository, owner="first", clients=_clients(reader), clock=_at(1),
                                 stuck_source=source)
    assert first.state == "retry_later"
    assert _gaps(repository) == []
    saved = _jobs(repository)[0]["payload"]["reading"]["capture_id"]
    assert sent == [expected]
    assert bool(route_calls) is tier1

    for path in root.rglob("*.yaml"):
        data = yaml.safe_load(path.read_text())
        if isinstance(data, dict) and data.get("id") == "lo_diag":
            data["title"] = "A later title never sent to the reader"
            path.write_text(yaml.safe_dump(data))
            break
    else:
        raise AssertionError("topic file missing")
    monkeypatch.setattr(pipeline, "_log", original_log)
    from learnloop.diagnosis.text_gaps import provenance

    def no_late_record(*args, **kwargs):
        raise AssertionError("publication reconstructed a reading")

    monkeypatch.setattr(provenance, "reading_record", no_late_record)
    second = process_next_gap_job(root, repository, owner="second", clients=_clients(reader), clock=_at(10),
                                  stuck_source=source)
    assert second.state == "done"
    assert sent == [expected]
    with repository.connection() as connection:
        assert connection.execute("SELECT count(*) FROM diagnosis_input_captures").fetchone()[0] == 1
        rows = connection.execute("SELECT capture_id FROM text_write_provenance WHERE kind = 'candidate'").fetchall()
        assert [row[0] for row in rows] == [saved]
        frozen = input_captures.require(connection, saved)
        names = [row["shown_name"] for row in json.loads(frozen.fragments_json) if "shown_name" in row]
        assert names == list(text.context["learning_objects"])
    third = process_next_gap_job(root, repository, owner="third", clients=_clients(reader), clock=_at(11),
                                 stuck_source=source)
    assert third is None


def test_capture_checkpoint_cannot_be_transplanted_to_another_job(tmp_path, monkeypatch):
    root, repository = _vault(tmp_path)
    monkeypatch.setattr(capture, "enabled", lambda vault: True)
    source = _StuckSource(stuck=True)
    enqueue(repository, source_kind="stuck_answer", source_id="first")
    original_log = pipeline._log

    def fail_publication(*args, **kwargs):
        raise RuntimeError("publication interrupted")

    monkeypatch.setattr(pipeline, "_log", fail_publication)
    result = process_next_gap_job(root, repository, owner="worker", clients=_clients(GapLLMFake(reading=BELIEF)),
                                  clock=_at(1), stuck_source=source)
    assert result.state == "retry_later"
    payload = _jobs(repository)[0]["payload"]
    enqueue(repository, source_kind="stuck_answer", source_id="other")
    with repository.atomic():
        repository.connection().execute("UPDATE learner_text_gap_jobs SET payload_json = ? WHERE source_id = 'other'",
                                        (json.dumps(payload),))
    monkeypatch.setattr(pipeline, "_log", original_log)
    result = process_next_gap_job(root, repository, owner="worker", clients=_clients(), clock=_at(2),
                                  stuck_source=source, source=("stuck_answer", "other"))
    assert result.state == "retry_later"
    assert "capture belongs to another job" in result.error
    assert _gaps(repository) == []


def test_predecessor_worker_does_not_capture_or_change_checkpoint_shape(tmp_path, monkeypatch):
    root, repository = _vault(tmp_path)
    assert not capture.enabled(load_vault(root))

    def no_capture(*args, **kwargs):
        raise AssertionError("predecessor entered capture boundary")

    monkeypatch.setattr(capture, "capture_context", no_capture)
    enqueue(repository, source_kind="stuck_answer", source_id="stuck")
    result = process_next_gap_job(root, repository, owner="worker", clients=_clients(GapLLMFake(reading=BELIEF)),
                                  clock=_at(1), stuck_source=_StuckSource(stuck=True))
    assert result.state == "done"
    assert "capture_id" not in _jobs(repository)[0]["payload"]["reading"]
    with repository.connection() as connection:
        assert connection.execute("SELECT count(*) FROM diagnosis_input_captures").fetchone()[0] == 0
        row = connection.execute("SELECT provenance_version, capture_id FROM text_write_provenance "
                                 "WHERE kind = 'candidate'").fetchone()
        from learnloop.db.stores.write_provenance import PROVENANCE_VERSION

        assert tuple(row) == (PROVENANCE_VERSION, None)


def test_capture_failure_prevents_reader_dispatch(tmp_path, monkeypatch):
    root, repository = _vault(tmp_path)
    monkeypatch.setattr(capture, "enabled", lambda vault: True)
    from learnloop import input_capture

    def fail_insert(*args, **kwargs):
        raise RuntimeError("capture persistence refused")

    monkeypatch.setattr(input_capture, "insert", fail_insert)
    enqueue(repository, source_kind="stuck_answer", source_id="stuck")
    reader = GapLLMFake(reading=BELIEF)
    result = process_next_gap_job(root, repository, owner="worker", clients=_clients(reader), clock=_at(1),
                                  stuck_source=_StuckSource(stuck=True))
    assert result.state == "retry_later"
    assert "capture persistence refused" in result.error
    assert reader.calls == []
    assert _gaps(repository) == []
    with repository.connection() as connection:
        assert connection.execute("SELECT count(*) FROM diagnosis_input_captures").fetchone()[0] == 0


def test_candidate_and_gap_roll_back_together_but_keep_the_paid_reading_capture(tmp_path, monkeypatch):
    from learnloop.db.stores import write_provenance

    root, repository = _vault(tmp_path)
    monkeypatch.setattr(capture, "enabled", lambda vault: True)
    enqueue(repository, source_kind="stuck_answer", source_id="stuck")
    source = _StuckSource(stuck=True)
    original = write_provenance.record_text_write

    def fail_output(*args, **kwargs):
        original(*args, **kwargs)
        raise RuntimeError("publication commit interrupted")

    monkeypatch.setattr(write_provenance, "record_text_write", fail_output)
    reader = GapLLMFake(reading=BELIEF)
    first = process_next_gap_job(root, repository, owner="worker", clients=_clients(reader), clock=_at(1),
                                 stuck_source=source)
    assert first.state == "retry_later"
    assert _gaps(repository) == []
    frozen_id = _jobs(repository)[0]["payload"]["reading"]["capture_id"]
    with repository.connection() as connection:
        assert connection.execute("SELECT count(*) FROM misconception_candidates").fetchone()[0] == 0
        assert connection.execute("SELECT count(*) FROM text_write_provenance").fetchone()[0] == 0
        input_captures.require(connection, frozen_id)
    monkeypatch.setattr(write_provenance, "record_text_write", original)
    second = process_next_gap_job(root, repository, owner="worker", clients=_clients(reader), clock=_at(10),
                                  stuck_source=source)
    assert second.state == "done"
    assert [purpose for purpose, _ in reader.calls].count("learner_gap_reading") == 1
    with repository.connection() as connection:
        assert connection.execute("SELECT count(*) FROM misconception_candidates").fetchone()[0] == 1
        assert connection.execute("SELECT count(*) FROM diagnosis_input_captures").fetchone()[0] == 1
        assert connection.execute("SELECT capture_id FROM text_write_provenance").fetchone()[0] == frozen_id


def test_stale_checkpoint_is_reread_as_a_recorded_live_repair(tmp_path, monkeypatch):
    root, repository = _vault(tmp_path)
    monkeypatch.setattr(capture, "enabled", lambda vault: True)
    source = _StuckSource(stuck=True)
    enqueue(repository, source_kind="stuck_answer", source_id="stuck")
    original = pipeline._log

    def interrupted(*args, **kwargs):
        raise RuntimeError("publication interrupted")

    monkeypatch.setattr(pipeline, "_log", interrupted)
    client = GapLLMFake(reading=BELIEF)
    first = process_next_gap_job(root, repository, owner="first", clients=_clients(client), clock=_at(1), stuck_source=source)
    assert first.state == "retry_later"
    job = _jobs(repository)[0]
    with repository.atomic(), repository.connection() as connection:
        frozen = input_captures.require(connection, job["payload"]["reading"]["capture_id"])
        from dataclasses import asdict

        values = asdict(frozen)
        for key in ("id", "semantic_hash", "capture_version"):
            values.pop(key)
        for key in ("cutoff", "fragments", "dependencies", "rendering"):
            values[key] = json.loads(values.pop(f"{key}_json"))
        values.pop("record_json")
        values["record"] = frozen.record
        values["algorithm_version"] = "older-algorithm"
        stale = input_captures.Capture.build(**values)
        input_captures.insert(connection, stale, recorded_at="then")
        payload = job["payload"]
        payload["reading"]["capture_id"] = stale.id
        payload["decided"]["reading"]["capture_id"] = stale.id
        connection.execute("UPDATE learner_text_gap_jobs SET payload_json = ? WHERE id = ?", (json.dumps(payload), job["id"]))
    monkeypatch.setattr(pipeline, "_log", original)
    result = process_next_gap_job(root, repository, owner="second", clients=_clients(client), clock=_at(10), stuck_source=source)
    assert result.state == "done"
    assert [purpose for purpose, _ in client.calls].count("learner_gap_reading") == 2
    payload = _jobs(repository)[0]["payload"]
    assert payload["capture_repairs"][0]["replaced_capture_id"] == stale.id
    assert payload["reading"]["capture_id"] != stale.id
    with repository.connection() as connection:
        assert input_captures.require(connection, stale.id) == stale
        assert connection.execute("SELECT capture_id FROM text_write_provenance WHERE kind = 'candidate'").fetchone()[0] == payload["reading"]["capture_id"]
