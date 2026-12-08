"""Prepared diagnosis capture through the real worker, including exported selection."""

import json

import pytest

from learnloop.algorithm_versions import (
    DIAGNOSIS_INPUT_CAPTURE_ALGORITHM_VERSION as TAG,
    NOT_RIGHT_NOW_ALGORITHM_VERSION as OLD,
)

from learnloop.db.repositories import Repository
from learnloop.db.stores import input_captures
from tests.diagnosis_input_provenance_helpers import ProvenanceFake, forbid_captures
from tests.split_live_helpers import at, drain_jobs, split_vault, submit
from tests.below_floor_upgrades import below_floor_upgrades  # noqa: F401  (the fixture, used by name)

#: The rows the second floor removed, for the upgrades across them below (tests/below_floor_upgrades.py).
pytestmark = pytest.mark.usefixtures("below_floor_upgrades")


@pytest.mark.parametrize("mode", ["full", "snapshot"])
def test_diagnosis_freezes_before_dispatch_and_publishes_reference(tmp_path, monkeypatch, mode):
    paths, vault, repository = split_vault(tmp_path, seed=False, version=TAG)
    vault.config.diagnosis.history_mode = mode

    seen = []

    class Diagnoser(ProvenanceFake):
        def _diagnosis(self, request, context):
            with repository.connection() as connection:
                rows = connection.execute("SELECT id FROM diagnosis_input_captures WHERE purpose = 'diagnosis'").fetchall()
                assert len(rows) == 2
                captures = [input_captures.require(connection, row[0]) for row in rows]
                original = next(row for row in captures if row.builder_version == "diagnosis_capture_v1")
                frozen = next(row for row in captures if row.builder_version == "transport_capture_v1")
                assert json.loads(frozen.rendering_json)["parent_capture_id"] == original.id
                assert json.loads(original.rendering_json)["request"]["sha256"] == input_captures.digest(request.prompt)
                assert json.loads(frozen.rendering_json)["request"]["sha256"] == input_captures.digest(request.prompt)
                if mode == "snapshot":
                    exports = connection.execute("SELECT id FROM diagnosis_input_captures WHERE purpose = 'diagnosis_export'").fetchall()
                    assert len(exports) == 1
                    exported = input_captures.require(connection, exports[0][0])
                    for fragment in json.loads(exported.fragments_json):
                        if fragment["id"].startswith("@"):
                            continue
                        path = request.workspace / fragment["id"]
                        assert input_captures.digest(path.read_text()) == fragment["sha256"]
            seen.append(frozen.id)
            return super()._diagnosis(request, context)

    client = Diagnoser()
    submit(vault, repository, client, when=at(1))
    outcomes = drain_jobs(vault, repository, client)
    assert seen
    assert all(row.state in ("done", "skipped") for row in outcomes)
    with repository.connection() as connection:
        row = connection.execute("SELECT capture_id, capture_selection_json FROM text_write_provenance WHERE kind = 'diagnosis'").fetchone()
        assert row[0] == seen[0]
        record = input_captures.resolve_references(connection, *row)
        assert record.inputs.answers
        if mode == "snapshot":
            assert json.loads(row[1])


def test_predecessor_diagnosis_never_enters_capture_boundary(tmp_path, monkeypatch):
    _, vault, repository = split_vault(tmp_path, seed=False, version=OLD)

    forbid_captures(monkeypatch)
    client = ProvenanceFake()
    submit(vault, repository, client, when=at(1))
    drain_jobs(vault, repository, client)
    with repository.connection() as connection:
        assert connection.execute("SELECT count(*) FROM diagnosis_input_captures").fetchone()[0] == 0
        row = connection.execute("SELECT capture_id, capture_selection_json FROM text_write_provenance WHERE kind = 'diagnosis'").fetchone()
        assert tuple(row) == (None, None)


def test_diagnosis_checkpoint_reuses_paid_result_after_publication_failure(tmp_path, monkeypatch):
    from learnloop.clock import FrozenClock
    from learnloop.diagnosis.split import jobs

    _, vault, repository = split_vault(tmp_path, seed=False, version=TAG)
    client = ProvenanceFake()
    submit(vault, repository, client, when=at(1))
    original = jobs.record_diagnosis_reads

    def interrupted(*args, **kwargs):
        if kwargs.get("capture_id"):
            raise RuntimeError("publication interrupted")
        return original(*args, **kwargs)

    monkeypatch.setattr(jobs, "record_diagnosis_reads", interrupted)
    with pytest.raises(RuntimeError, match="publication interrupted"):
        jobs.process_next_job(vault, repository, kind="diagnose", owner="first", client_factory=lambda: client,
                              clock=FrozenClock(at(2)))
    calls = len(client.calls)
    checkpoint = repository.post_attempt_jobs(kind="diagnose")[0]["payload"].get("captured_outcome")
    assert checkpoint and checkpoint["capture_id"]
    monkeypatch.setattr(jobs, "record_diagnosis_reads", original)
    result = jobs.process_next_job(vault, repository, kind="diagnose", owner="second", client_factory=lambda: client,
                                  clock=FrozenClock(at(40)))
    assert result.state == "done"
    assert len(client.calls) == calls


def test_unbound_diagnosis_checkpoint_gets_recorded_live_reread(tmp_path, monkeypatch):
    from learnloop.clock import FrozenClock
    from learnloop.diagnosis.split import jobs

    _, vault, repository = split_vault(tmp_path, seed=False, version=TAG)
    client = ProvenanceFake()
    submit(vault, repository, client, when=at(1))
    original = jobs.record_diagnosis_reads

    def interrupted(*args, **kwargs):
        if kwargs.get("capture_id"):
            raise RuntimeError("publication interrupted")
        return original(*args, **kwargs)

    monkeypatch.setattr(jobs, "record_diagnosis_reads", interrupted)
    with pytest.raises(RuntimeError, match="publication interrupted"):
        jobs.process_next_job(vault, repository, kind="diagnose", owner="first", client_factory=lambda: client,
                              clock=FrozenClock(at(2)))
    job = repository.post_attempt_jobs(kind="diagnose")[0]
    old = job["payload"]["captured_outcome"]["capture_id"]
    payload = job["payload"]
    payload["captured_outcome"]["capture_id"] = None
    with repository.atomic(), repository.connection() as connection:
        connection.execute("UPDATE post_attempt_jobs SET payload_json = ? WHERE id = ?", (json.dumps(payload), job["id"]))
    calls = len(client.calls)
    monkeypatch.setattr(jobs, "record_diagnosis_reads", original)
    result = jobs.process_next_job(vault, repository, kind="diagnose", owner="second", client_factory=lambda: client,
                                  clock=FrozenClock(at(40)))
    assert result.state == "done"
    assert len(client.calls) > calls
    payload = repository.post_attempt_jobs(kind="diagnose")[0]["payload"]
    assert payload["capture_repairs"][0]["reason"] == "capture_missing"
    with repository.connection() as connection:
        assert input_captures.require(connection, old)
        assert connection.execute("SELECT capture_id FROM text_write_provenance WHERE kind = 'diagnosis'").fetchone()[0] != old


@pytest.mark.parametrize("activity, how, sentinel", [
    (None, "unreported", "@unreported"),
    (lambda root: ["cat ../outside.md"], "outside", "@outside"),
    (lambda root: ["find . -type f"], "whole", None),
    (lambda root: ["cat INDEX.md"], "entries", None),
])
def test_snapshot_selection_references_only_frozen_entries(tmp_path, monkeypatch, activity, how, sentinel):
    _, vault, repository = split_vault(tmp_path, seed=False, version=TAG)
    vault.config.diagnosis.history_mode = "snapshot"
    client = ProvenanceFake(activity=activity)
    submit(vault, repository, client, when=at(1))
    drain_jobs(vault, repository, client)
    with repository.connection() as connection:
        row = connection.execute("SELECT capture_id, capture_selection_json FROM text_write_provenance WHERE kind = 'diagnosis'").fetchone()
        assert row
        selections = json.loads(row[1])
        chosen = selections[0]["fragments"]
        frozen = input_captures.require(connection, selections[0]["capture_id"])
        ids = {entry["id"] for entry in json.loads(frozen.fragments_json)}
        assert set(chosen) <= ids
        if sentinel:
            assert sentinel in chosen
            assert not input_captures.resolve_references(connection, *row).complete
        elif how == "entries":
            assert chosen == ["INDEX.md"]
        else:
            assert set(chosen) == ids - {"@unreported", "@outside"}


def test_diagnosis_lease_lost_in_model_publishes_no_diagnosis(tmp_path, monkeypatch):
    from learnloop.clock import FrozenClock
    from learnloop.diagnosis.split import jobs

    _, vault, repository = split_vault(tmp_path, seed=False, version=TAG)

    class Diagnoser(ProvenanceFake):
        def _diagnosis(self, request, context):
            result = super()._diagnosis(request, context)
            assert repository.lease_next_post_attempt_job(kind="diagnose", owner="replacement", lease_seconds=60,
                                                          clock=FrozenClock(at(40)))
            return result

    client = Diagnoser()
    submit(vault, repository, client, when=at(1))
    result = jobs.process_next_job(vault, repository, kind="diagnose", owner="original", client_factory=lambda: client,
                                  clock=FrozenClock(at(2)))
    assert result.state == "lease_lost"
    with repository.connection() as connection:
        assert connection.execute("SELECT count(*) FROM attempt_diagnoses").fetchone()[0] == 0
        assert connection.execute("SELECT count(*) FROM text_write_provenance WHERE kind = 'diagnosis'").fetchone()[0] == 0


def test_snapshot_entry_retains_its_shown_names(tmp_path, monkeypatch):
    _, vault, repository = split_vault(tmp_path, seed=False, version=TAG)
    vault.config.diagnosis.history_mode = "snapshot"
    client = ProvenanceFake(activity=lambda root: ["cat graph/learning_objects.md"])
    submit(vault, repository, client, when=at(1))
    drain_jobs(vault, repository, client)
    with repository.connection() as connection:
        ref = connection.execute("SELECT id FROM diagnosis_input_captures WHERE purpose = 'diagnosis_export'").fetchone()[0]
        frozen = input_captures.require(connection, ref)
    graph = next(row for row in json.loads(frozen.fragments_json) if row["id"] == "graph/learning_objects.md")
    assert {(row["topic_id"], row["shown_name"]) for row in graph["names"]} == {
        (topic.id, topic.title) for topic in vault.learning_objects.values()
    }
    assert all(row["name_role"] == "title" and row["shown_name_sha256"] == input_captures.digest(row["shown_name"])
               for row in graph["names"])


@pytest.mark.parametrize("cycle", [False, True])
@pytest.mark.parametrize("phase", ["before_freeze", "during_call"])
def test_nested_producer_race_is_frozen_or_explicitly_incomplete(tmp_path, monkeypatch, cycle, phase):
    import sqlite3
    from learnloop.db.stores.write_provenance import grading_marks
    from learnloop.diagnosis.split import capture as adapter

    from tests.mcp_world import c4_receipt

    monkeypatch.setattr(Repository, "insert_diagnostic_augmentation_receipt", lambda *args, **kwargs: None)
    paths, vault, repository = split_vault(tmp_path, seed=False, version=OLD)
    client = ProvenanceFake()
    first = submit(vault, repository, client, item_id="pi_unrelated_001", when=at(1), pipeline=False)
    middle = submit(vault, repository, client, item_id="pi_eigen_001", when=at(2), pipeline=False)
    second = submit(vault, repository, client, when=at(3), pipeline=False)
    with repository.atomic(), repository.connection() as connection:
        c4_receipt(connection, middle.attempt_id, [first.attempt_id])
        c4_receipt(connection, second.attempt_id, [middle.attempt_id])
        if cycle:
            c4_receipt(connection, first.attempt_id, [second.attempt_id])
    from learnloop.ops.upgrades import upgrade
    from learnloop.vault.loader import load_vault

    assert upgrade(paths.root, to=TAG).upgraded
    vault = load_vault(paths.root)
    # A repository keeps the tag it was made under; the predecessor's would be refused by the fence from here on.
    repository = Repository(paths.sqlite_path)
    current = submit(vault, repository, client, when=at(4))
    original = adapter.prepare
    seen = []

    def replace_child():
        with sqlite3.connect(repository.sqlite_path) as connection:
            connection.execute("UPDATE grading_evidence SET superseded_at = 'later' WHERE attempt_id = ?",
                               (first.attempt_id,))

    def prepare(*args, **kwargs):
        assert first.attempt_id not in {row.attempt_id for row in args[2].reads.attempts}
        if phase == "before_freeze":
            replace_child()
        result = original(*args, **kwargs)
        with repository.connection() as connection:
            seen.append(input_captures.require(connection, result[0].capture_id))
        return result

    class RacingDiagnoser(ProvenanceFake):
        def _diagnosis(self, request, context):
            if phase == "during_call":
                replace_child()
            return super()._diagnosis(request, context)

    monkeypatch.setattr(adapter, "prepare", prepare)
    with repository.connection() as connection:
        before = grading_marks(connection)[first.attempt_id]
    drain_jobs(vault, repository, RacingDiagnoser())
    assert seen and current.attempt_id
    for frozen in seen:
        assert not frozen.record.complete
        assert "legacy_dependency_revision_unknown" in frozen.record.missing
        if phase == "before_freeze":
            assert f"dependency_revision_changed:{first.attempt_id}" in frozen.record.missing
        else:
            assert f"dependency_revision_changed:{first.attempt_id}" not in frozen.record.missing
        nodes = json.loads(frozen.dependencies_json)["nodes"]
        assert any(node.get("id") == first.attempt_id and node.get("grading_mark") == before for node in nodes)
        with repository.connection() as connection:
            assert input_captures.require(connection, frozen.id) == frozen
