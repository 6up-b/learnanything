"""The durable input ledger preserves evidence independently of output retries."""

import json
import sqlite3

import pytest

from learnloop.db.connection import connect
from learnloop.db.migrate import apply_migrations
from learnloop.db.stores import input_captures as captures
from learnloop.db.stores import legacy_captures
from learnloop.db.stores.write_provenance import Inputs, WriteRecord
from learnloop.db.table_roles import TableRole, role_for_table


@pytest.fixture
def connection(tmp_path):
    path = tmp_path / "capture.sqlite"
    apply_migrations(path)
    with connect(path) as connection:
        yield connection


def capture(**changes):
    values = dict(
        owner_kind="diagnosis_job", owner_id="job-a", owner_revision="request-a", purpose="diagnosis",
        algorithm_version="synthetic", builder_version="synthetic-builder", prompt_version="synthetic-prompt",
        basis="captured_at_context_build", cutoff={"policy": "history_v1"}, fragments=[],
        dependencies={"nodes": [], "edges": []},
        record=WriteRecord(Inputs.of(answers={"answer-a": "contract-a"})),
        rendering={"request": {"sha256": "synthetic", "bytes": 9, "payload_state": "missing"}},
    )
    values.update(changes)
    return captures.Capture.build(**values)


def test_identity_is_owner_scoped_and_time_independent(connection):
    first = capture()
    assert captures.insert(connection, first, recorded_at="first") == first.id
    assert captures.insert(connection, capture(), recorded_at="later") == first.id
    assert captures.get(connection, first.id) == first
    assert capture(owner_id="job-b").id != first.id
    assert capture(owner_revision="request-b").id != first.id
    assert connection.execute("SELECT count(*) FROM diagnosis_input_captures").fetchone()[0] == 1
    assert role_for_table("diagnosis_input_captures") is TableRole.RAW_LEDGER


@pytest.mark.parametrize("attack", ["update", "delete", "replace_id", "replace_owner"])
def test_both_keys_are_immutable_even_without_recursive_triggers(connection, attack):
    value = capture()
    captures.insert(connection, value, recorded_at="first")
    connection.execute("PRAGMA recursive_triggers=OFF")
    columns = [row[1] for row in connection.execute("PRAGMA table_info(diagnosis_input_captures)")]
    with pytest.raises(sqlite3.IntegrityError):
        if attack == "update":
            connection.execute("UPDATE diagnosis_input_captures SET owner_id='other'")
        elif attack == "delete":
            connection.execute("DELETE FROM diagnosis_input_captures")
        else:
            changed = "owner_id" if attack == "replace_id" else "id"
            selected = ", ".join("'other'" if column == changed else column for column in columns)
            connection.execute(
                f"INSERT OR REPLACE INTO diagnosis_input_captures ({', '.join(columns)}) "
                f"SELECT {selected} FROM diagnosis_input_captures"
            )
    assert captures.get(connection, value.id) == value


def test_capture_rolls_back_with_its_transaction(connection):
    connection.commit()
    connection.execute("BEGIN")
    captures.insert(connection, capture(), recorded_at="first")
    connection.rollback()
    assert captures.get(connection, capture().id) is None


def test_conflicting_identity_is_rejected(connection):
    from dataclasses import replace

    value = capture()
    captures.insert(connection, value, recorded_at="first")
    with pytest.raises(captures.CaptureIntegrityError):
        captures.insert(connection, replace(value, record_json=json.dumps({"complete": True})), recorded_at="later")


def test_missing_capture_requires_live_repair(connection):
    with pytest.raises(captures.CaptureIntegrityError, match="live repair"):
        captures.require(connection, "missing")
    assert connection.execute("SELECT count(*) FROM diagnosis_input_captures").fetchone()[0] == 0


def test_output_reference_fails_closed_for_old_decoders_and_resolves_for_new(connection):
    from learnloop.db.stores.write_provenance import record_text_write, stored_record

    value = capture()
    captures.insert(connection, value, recorded_at="first")
    record_text_write(connection, kind="diagnosis", record_id="diagnosis-a", text="summary", writer="diagnoser",
                      record=WriteRecord(), capture_id=value.id)
    row = connection.execute("SELECT complete, inputs_json, incomplete_reasons_json FROM text_write_provenance").fetchone()
    assert row[0] == 0 and json.loads(row[1]) == {}
    assert json.loads(row[2]) == ["capture_reference_required"]
    assert stored_record(connection, "diagnosis", "diagnosis-a").record == value.record
    with pytest.raises(captures.CaptureIntegrityError, match="live repair"):
        record_text_write(connection, kind="diagnosis", record_id="diagnosis-b", text="other", writer="diagnoser",
                          record=WriteRecord(), capture_id="missing")
    assert connection.execute("SELECT count(*) FROM text_write_provenance").fetchone()[0] == 1


def test_legacy_reconstruction_preserves_evidence_and_every_union_contribution(connection):
    from learnloop.db.stores.write_provenance import record_text_write, stored_record

    old = WriteRecord(Inputs.of(answers={"answer-a": "original-contract"}, topics=["original-topic"]))
    old_id = record_text_write(connection, kind="diagnosis", record_id="diagnosis-a", text="summary",
                               writer="old-diagnoser", record=old)
    before = connection.execute("SELECT * FROM text_write_provenance").fetchall()
    assert legacy_captures.reconstruct_legacy(connection, algorithm_version="synthetic", recorded_at="activation") == 1
    assert legacy_captures.reconstruct_legacy(connection, algorithm_version="synthetic", recorded_at="retry") == 0
    assert connection.execute("SELECT * FROM text_write_provenance").fetchall() == before
    legacy = captures.legacy_for_write(connection, old_id)
    assert legacy.basis == "legacy_reconstructed"
    assert legacy.record.inputs == old.inputs
    assert not legacy.record.complete
    assert "legacy_shown_names_unknown" in legacy.record.missing
    assert "legacy_dependency_revision_unknown" in legacy.record.missing
    value = capture()
    captures.insert(connection, value, recorded_at="new")
    record_text_write(connection, kind="diagnosis", record_id="diagnosis-a", text="summary", writer="new-diagnoser",
                      record=WriteRecord(), capture_id=value.id)
    assert not stored_record(connection, "diagnosis", "diagnosis-a", capture_only=True).record.complete
    assert "original-contract" in stored_record(connection, "diagnosis", "diagnosis-a", capture_only=True).record.inputs.answers["answer-a"]


def test_rebuild_validation_never_writes_or_reconstructs(connection):
    from learnloop.db.stores.write_provenance import record_text_write

    value = capture()
    captures.insert(connection, value, recorded_at="first")
    record_text_write(connection, kind="diagnosis", record_id="diagnosis-a", text="summary", writer="diagnoser",
                      record=WriteRecord(), capture_id=value.id)
    connection.execute("CREATE TEMP TRIGGER deny_capture BEFORE INSERT ON diagnosis_input_captures "
                       "BEGIN SELECT RAISE(ABORT, 'raw write during rebuild'); END")
    connection.execute("CREATE TEMP TRIGGER deny_provenance BEFORE INSERT ON text_write_provenance "
                       "BEGIN SELECT RAISE(ABORT, 'raw write during rebuild'); END")
    captures.validate_references(connection)
    # Simulate corruption outside the normal, append-only write doors.
    connection.execute("DROP TRIGGER diagnosis_input_captures_no_delete")
    connection.commit()
    connection.execute("PRAGMA foreign_keys=OFF")
    connection.execute("DELETE FROM diagnosis_input_captures")
    with pytest.raises(captures.CaptureIntegrityError, match="live repair"):
        captures.validate_references(connection)


def test_nested_legacy_c4_keeps_edges_and_never_invents_dependency_contracts(connection):
    from tests.mcp_world import c4_receipt

    c4_receipt(connection, "A", ["B"])
    c4_receipt(connection, "B", ["C"])
    c4_receipt(connection, "C", ["A"])
    original = WriteRecord(Inputs.of(answers={"A": "contract-A"}))
    record, graph = captures.dependency_graph(connection, original)
    assert not record.complete
    assert "legacy_dependency_revision_unknown" in record.missing
    assert record.inputs.answers == {"A": ("contract-A",), "B": (None,), "C": (None,)}
    assert {(edge["from_id"], edge["to_id"]) for edge in graph["edges"] if edge["kind"] == "c4"} == {
        ("A", "B"), ("B", "C"), ("C", "A"),
    }
    assert len({node["identity"] for node in graph["nodes"]}) == len(graph["nodes"])


def test_missing_or_unreadable_c4_is_incomplete(connection):
    from tests.mcp_world import c4_receipt

    c4_receipt(connection, "A", ["missing"])
    record, graph = captures.dependency_graph(connection, WriteRecord(Inputs.of(answers={"A": "contract"})))
    assert not record.complete
    assert any(node["id"] == "missing" for node in graph["nodes"])
    assert "legacy_dependency_revision_unknown" in record.missing


def test_capture_and_delayed_output_refuse_a_stale_writer(connection):
    from learnloop.db import writer_fence
    from learnloop.db.stores.write_provenance import record_text_write

    value = capture()
    captures.insert(connection, value, recorded_at="first")
    connection.execute("INSERT INTO writer_fence VALUES (1, 'successor', 'now')")
    connection.create_function(writer_fence.TAG_FUNCTION_PREFIX + "predecessor", 0, lambda: None)
    with pytest.raises(writer_fence.WriterFenceRefusal):
        captures.insert(connection, capture(owner_id="another-job"), recorded_at="later")
    with pytest.raises(writer_fence.WriterFenceRefusal):
        record_text_write(connection, kind="diagnosis", record_id="diagnosis", text="summary", writer="diagnoser",
                          record=WriteRecord(), capture_id=value.id)
    assert connection.execute("SELECT count(*) FROM text_write_provenance").fetchone()[0] == 0


@pytest.mark.parametrize("payload", [None, "partial", "the exact request"])
def test_payload_availability_is_independent_of_semantic_completeness(payload):
    value = capture(rendering={"request": {"sha256": captures.digest("the exact request"), "bytes": 17}})
    assert value.record.complete
    report = captures.payload_report(value, payload)
    assert report["state"] == ("exact" if payload == "the exact request" else "missing")
    assert report["capture_id"] == value.id


def test_a_captured_grading_never_reopens_a_current_c4_head(connection):
    from learnloop.db.stores.write_provenance import record_text_write
    from tests.mcp_world import c4_receipt

    value = capture(record=WriteRecord(Inputs.of(answers={"A": "A1", "B": "B1"})))
    captures.insert(connection, value, recorded_at="first")
    record_text_write(connection, kind="grading", record_id="A", text=None, writer="grader",
                      record=WriteRecord(), capture_id=value.id)
    c4_receipt(connection, "A", ["B"])
    record_text_write(connection, kind="grading", record_id="B", text=None, writer="later-regrade",
                      record=WriteRecord(Inputs.of(answers={"B": "B2"})))
    record, graph = captures.dependency_graph(connection, WriteRecord(Inputs.of(answers={"A": "A1"})))
    assert record.complete
    assert record.inputs.answers["B"] == ("B1",)
    assert any(edge["kind"] == "capture" for edge in graph["edges"])


def test_schema_refuses_a_selection_of_an_unknown_capture(connection):
    with pytest.raises(sqlite3.IntegrityError):
        connection.execute(
            "INSERT INTO text_write_provenance(id, kind, record_id, writer, complete, incomplete_reasons_json, "
            "inputs_json, provenance_version, created_at, capture_selection_json) "
            "VALUES ('output', 'diagnosis', 'diagnosis', 'diagnoser', 0, ?, '{}', ?, 'now', ?)",
            ('["capture_reference_required"]', captures.REFERENCE_VERSION,
             '[{"capture_id":"absent","fragments":["body"]}]'),
        )


def test_dependency_set_order_does_not_change_capture_identity():
    graph = {"nodes": [{"kind": "answer", "id": "B"}, {"kind": "answer", "id": "A"}],
             "edges": [{"from": "A", "to": "B"}, {"from": "B", "to": "A"}]}
    reordered = {"nodes": list(reversed(graph["nodes"])), "edges": list(reversed(graph["edges"]))}
    assert capture(dependencies=graph).id == capture(dependencies=reordered).id


def test_empty_selection_cannot_promote_an_incomplete_capture(connection):
    value = capture(record=WriteRecord.incomplete("legacy_shown_names_unknown"))
    captures.insert(connection, value, recorded_at="now")
    assert not captures.resolve(connection, value.id, []).complete


def test_text_reference_cannot_be_replaced_with_recursive_triggers_off(connection):
    from learnloop.db.stores.write_provenance import record_text_write

    row_id = record_text_write(connection, kind="diagnosis", record_id="diagnosis", text="original", writer="old",
                               record=WriteRecord())
    columns = [row[1] for row in connection.execute("PRAGMA table_info(text_write_provenance)")]
    before = connection.execute("SELECT * FROM text_write_provenance WHERE id = ?", (row_id,)).fetchone()
    connection.execute("PRAGMA recursive_triggers=OFF")
    selected = ", ".join("'rewritten'" if column == "writer" else column for column in columns)
    with pytest.raises(sqlite3.IntegrityError, match="immutable"):
        connection.execute(f"INSERT OR REPLACE INTO text_write_provenance ({', '.join(columns)}) "
                           f"SELECT {selected} FROM text_write_provenance")
    assert connection.execute("SELECT * FROM text_write_provenance WHERE id = ?", (row_id,)).fetchone() == before
