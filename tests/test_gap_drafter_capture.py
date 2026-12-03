"""Drafter inputs survive a checkpoint and are owned before file publication."""

import json

import pytest

from learnloop.db.stores import input_captures
from learnloop.diagnosis.text_gaps import actions, capture
from learnloop.diagnosis.text_gaps.jobs import enqueue, process_next_gap_job
from learnloop.vault.loader import load_vault
from tests.learner_text_gaps_review_helpers import (
    EIGENVECTOR_GAP, _StuckSource, _at, _clients, _created_los, _jobs, _vault,
)
from tests.text_gap_fakes import GapLLMFake


def test_draft_capture_precedes_dispatch_and_is_reused_for_publication(tmp_path, monkeypatch):
    root, repository = _vault(tmp_path)
    monkeypatch.setattr(capture, "enabled", lambda vault: True)
    sent = []

    class Drafter(GapLLMFake):
        def complete(self, request):
            if request.purpose == "learner_gap_prerequisite_draft":
                with repository.connection() as connection:
                    rows = connection.execute("SELECT id FROM diagnosis_input_captures WHERE purpose = ?",
                                              (request.purpose,)).fetchall()
                    assert len(rows) == 1
                    frozen = input_captures.require(connection, rows[0][0])
                assert json.loads(frozen.rendering_json)["request"]["sha256"] == input_captures.digest(request.prompt)
                sent.append(request.prompt)
            return super().complete(request)

    client = Drafter(reading=EIGENVECTOR_GAP)
    enqueue(repository, source_kind="stuck_answer", source_id="stuck")
    original = actions.write_created_prerequisite

    def interrupted(*args, **kwargs):
        raise RuntimeError("file publication interrupted")

    monkeypatch.setattr(actions, "write_created_prerequisite", interrupted)
    result = process_next_gap_job(root, repository, owner="first", clients=_clients(client), clock=_at(1),
                                  stuck_source=_StuckSource(stuck=True))
    assert result.state == "retry_later"
    saved = _jobs(repository)[0]["payload"]["created"]["capture_id"]
    assert _created_los(root) == []
    monkeypatch.setattr(actions, "write_created_prerequisite", original)
    result = process_next_gap_job(root, repository, owner="second", clients=_clients(client), clock=_at(10),
                                  stuck_source=_StuckSource(stuck=True))
    assert result.state == "done"
    assert len(sent) == 1
    assert len(_created_los(root)) == 1
    with repository.connection() as connection:
        row = connection.execute("SELECT capture_id FROM text_write_provenance WHERE writer = 'prerequisite_drafter'").fetchone()
        assert row[0] == saved


def test_predecessor_draft_keeps_checkpoint_shape_without_capture(tmp_path, monkeypatch):
    root, repository = _vault(tmp_path)
    assert not capture.enabled(load_vault(root))

    def forbidden(*args, **kwargs):
        pytest.fail("predecessor entered capture boundary")

    monkeypatch.setattr(capture, "capture_context", forbidden)
    enqueue(repository, source_kind="stuck_answer", source_id="stuck")
    result = process_next_gap_job(root, repository, owner="worker", clients=_clients(GapLLMFake(reading=EIGENVECTOR_GAP)),
                                  clock=_at(1), stuck_source=_StuckSource(stuck=True))
    assert result.state == "done"
    created = _jobs(repository)[0]["payload"]["created"]
    assert "capture_id" not in created
    with repository.connection() as connection:
        assert connection.execute("SELECT count(*) FROM diagnosis_input_captures").fetchone()[0] == 0
        assert connection.execute("SELECT capture_id FROM text_write_provenance WHERE writer = 'prerequisite_drafter'").fetchone()[0] is None


def test_lease_lost_during_draft_publishes_no_content_files(tmp_path, monkeypatch):
    from learnloop.db.stores import learner_gaps

    root, repository = _vault(tmp_path)
    monkeypatch.setattr(capture, "enabled", lambda vault: True)
    enqueue(repository, source_kind="stuck_answer", source_id="stuck")

    class Drafter(GapLLMFake):
        def complete(self, request):
            result = super().complete(request)
            if request.purpose == "learner_gap_prerequisite_draft":
                with repository.atomic():
                    assert learner_gaps.lease_next_job(repository.connection(), owner="replacement",
                                                       now="2099-01-01T00:00:00Z", lease_seconds=60)
            return result

    result = process_next_gap_job(root, repository, owner="original", clients=_clients(Drafter(reading=EIGENVECTOR_GAP)),
                                  clock=_at(1), stuck_source=_StuckSource(stuck=True))
    assert result.state == "lease_lost"
    assert _created_los(root) == []


def test_draft_publication_takes_vault_lock_before_database_lock(tmp_path, monkeypatch):
    from contextlib import contextmanager
    from learnloop import vault_lock

    root, repository = _vault(tmp_path)
    monkeypatch.setattr(capture, "enabled", lambda vault: True)
    original = vault_lock.vault_mutation_lock
    seen = []

    @contextmanager
    def ordered(root, **kwargs):
        if kwargs.get("purpose") == "captured_prerequisite_publication":
            assert not repository.connection().in_transaction
            seen.append(True)
        with original(root, **kwargs) as held:
            yield held

    monkeypatch.setattr(vault_lock, "vault_mutation_lock", ordered)
    enqueue(repository, source_kind="stuck_answer", source_id="stuck")
    result = process_next_gap_job(root, repository, owner="worker", clients=_clients(GapLLMFake(reading=EIGENVECTOR_GAP)),
                                  clock=_at(1), stuck_source=_StuckSource(stuck=True))
    assert result.state == "done"
    assert seen == [True]


def test_unbound_draft_checkpoint_is_reread_before_any_file_publication(tmp_path, monkeypatch):
    import json

    root, repository = _vault(tmp_path)
    monkeypatch.setattr(capture, "enabled", lambda vault: True)
    client = GapLLMFake(reading=EIGENVECTOR_GAP)
    enqueue(repository, source_kind="stuck_answer", source_id="stuck")
    original = actions.write_created_prerequisite

    def interrupted(*args, **kwargs):
        raise RuntimeError("file publication interrupted")

    monkeypatch.setattr(actions, "write_created_prerequisite", interrupted)
    first = process_next_gap_job(root, repository, owner="first", clients=_clients(client), clock=_at(1),
                                 stuck_source=_StuckSource(stuck=True))
    assert first.state == "retry_later"
    job = _jobs(repository)[0]
    payload = job["payload"]
    payload["created"].pop("capture_id")
    with repository.atomic(), repository.connection() as connection:
        connection.execute("UPDATE learner_text_gap_jobs SET payload_json = ? WHERE id = ?", (json.dumps(payload), job["id"]))
    monkeypatch.setattr(actions, "write_created_prerequisite", original)
    result = process_next_gap_job(root, repository, owner="second", clients=_clients(client), clock=_at(10),
                                  stuck_source=_StuckSource(stuck=True))
    assert result.state == "done"
    assert [purpose for purpose, _ in client.calls].count("learner_gap_prerequisite_draft") == 2
    payload = _jobs(repository)[0]["payload"]
    assert payload["capture_repairs"][0]["reason"] == "capture_missing"
    assert payload["created"]["capture_id"]


@pytest.mark.parametrize("partial", ["concept", "files_and_edge"])
def test_stale_partial_draft_is_repaired_without_orphaning_files(tmp_path, monkeypatch, partial):
    from learnloop.vault import writer

    root, repository = _vault(tmp_path)
    monkeypatch.setattr(capture, "enabled", lambda vault: True)
    client = GapLLMFake(reading=EIGENVECTOR_GAP)
    enqueue(repository, source_kind="stuck_answer", source_id="stuck")
    original = actions.write_created_prerequisite
    original_lo = writer.upsert_learning_object

    def interrupted(*args, **kwargs):
        if partial == "files_and_edge":
            original(*args, **kwargs)
        raise RuntimeError("partial files")

    if partial == "concept":
        monkeypatch.setattr(writer, "upsert_learning_object", interrupted)
    else:
        monkeypatch.setattr(actions, "write_created_prerequisite", interrupted)
    result = process_next_gap_job(root, repository, owner="first", clients=_clients(client), clock=_at(1),
                                  stuck_source=_StuckSource(stuck=True))
    assert result.state == "retry_later"
    job = _jobs(repository)[0]
    payload = job["payload"]
    old = payload["created"].pop("capture_id")
    saved_ids = {key: payload["created"][key] for key in ("concept_id", "learning_object_id", "edge_id")}
    files = {path: path.read_bytes() for path in root.rglob("*.yaml") if path.name != "relations.yaml"}
    edges = {edge.id: edge for edge in actions.edges_on_disk(load_vault(root))}
    with repository.atomic(), repository.connection() as connection:
        connection.execute("UPDATE learner_text_gap_jobs SET payload_json = ? WHERE id = ?", (json.dumps(payload), job["id"]))
    monkeypatch.setattr(writer, "upsert_learning_object", original_lo)
    monkeypatch.setattr(actions, "write_created_prerequisite", original)
    result = process_next_gap_job(root, repository, owner="second", clients=_clients(client), clock=_at(10),
                                  stuck_source=_StuckSource(stuck=True))
    assert result.state == "done"
    assert [purpose for purpose, _ in client.calls].count("learner_gap_prerequisite_draft") == 1
    saved = _jobs(repository)[0]["payload"]
    assert all(saved["created"][key] == value for key, value in saved_ids.items())
    assert saved["capture_repairs"][0]["action"] == "retain_partial_publication"
    assert all(path.read_bytes() == data for path, data in files.items())
    repaired_edges = {edge.id: edge for edge in actions.edges_on_disk(load_vault(root))}
    assert all(repaired_edges[key] == edge for key, edge in edges.items())
    assert set(repaired_edges) == set(edges) | {saved_ids["edge_id"]}
    with repository.connection() as connection:
        row = connection.execute("SELECT capture_id FROM text_write_provenance WHERE writer = 'prerequisite_drafter'").fetchone()
        frozen = input_captures.require(connection, row[0])
        assert not frozen.record.complete
        assert "partial_draft_original_inputs_unverified" in frozen.record.missing
        assert input_captures.require(connection, old)
