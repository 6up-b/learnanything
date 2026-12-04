"""An evidence packet reads a model input through its one capture: the request's bytes are exact only where a kept
receipt holds them, and missing otherwise (a nested or withheld call, an exported snapshot file), never rebuilt."""

from __future__ import annotations

import json

import pytest

from learnloop.algorithm_versions import DIAGNOSIS_INPUT_CAPTURE_ALGORITHM_VERSION as TAG
from learnloop.db.connection import connect
from learnloop.db.migrate import apply_migrations
from learnloop.db.stores import input_captures
from learnloop.db.stores.write_provenance import Inputs, WriteRecord
from tests.diagnosis_input_provenance_helpers import SVD_WRONG, ProvenanceFake
from tests.split_live_helpers import at, drain_jobs, split_vault, submit

SENT = "Diagnose this answer.\nQuestion: Write the SVD of A."


def _capture(connection, request):
    capture = input_captures.Capture.build(
        owner_kind="diagnosis_job", owner_id="job", owner_revision="r", purpose="diagnosis",
        basis="captured_at_context_build", algorithm_version=TAG, builder_version="b", prompt_version="p",
        cutoff={"policy": "history_v1"}, fragments=[{"id": "request", "sha256": input_captures.digest(request),
                                                    "bytes": len(request.encode("utf-8"))}],
        dependencies={"nodes": [], "edges": []}, record=WriteRecord(Inputs.of(answers={"att": "acv"})),
        rendering={"request": {"sha256": input_captures.digest(request), "bytes": len(request.encode("utf-8")),
                               "payload_state": "missing"}},
    )
    input_captures.insert(connection, capture, recorded_at="now")
    return capture.id


def _receipt(connection, receipt_id, text):
    connection.execute(
        "INSERT INTO model_call_receipts(id, owner_kind, owner_id, purpose, input_text, status, started_at) "
        "VALUES (?, 'attempt_diagnosis', 'att', 'diagnosis', ?, 'completed', '2026-09-01T00:00:00Z')",
        (receipt_id, text))


@pytest.mark.parametrize("kept, state", [(None, "missing"), ("withheld", "missing"), ("other", "missing"),
                                         ("exact", "exact")])
def test_the_request_is_exact_only_where_a_receipt_kept_its_bytes(tmp_path, kept, state):
    path = tmp_path / "s.sqlite"
    apply_migrations(path)
    with connect(path) as connection:
        capture_id = _capture(connection, SENT)
        if kept == "withheld":
            _receipt(connection, "call", None)
        elif kept == "other":
            other = SENT.replace("SVD", "QRD")
            # Equal UTF-8 length, other bytes: only the hash can tell them apart.
            assert len(other.encode("utf-8")) == len(SENT.encode("utf-8")) and other != SENT
            _receipt(connection, "call", other)
        elif kept == "exact":
            _receipt(connection, "call", SENT)
        packet = input_captures.packet_detail(connection, capture_id)
    assert packet["detail_table"] == "diagnosis_input_captures" and packet["detail_id"] == capture_id
    assert packet["request"]["state"] == state
    assert packet["request"]["sha256"] == input_captures.digest(SENT)
    # The dependency record is kept whatever happened to the bytes.
    assert packet["complete"] and packet["cutoff"] == {"policy": "history_v1"}


def test_a_live_diagnosis_s_packets_are_exact_exactly_where_a_receipt_kept_the_bytes(tmp_path):
    paths, vault, repository = split_vault(tmp_path, seed=False, version=TAG)
    client = ProvenanceFake()
    submit(vault, repository, client, answer=SVD_WRONG, when=at(1))
    drain_jobs(vault, repository, client)
    with repository.connection() as connection:
        roots = {text for (text,) in connection.execute(
            "SELECT input_text FROM model_call_receipts WHERE owner_kind = 'attempt_diagnosis' "
            "AND input_text IS NOT NULL")}
        packets = [input_captures.packet_detail(connection, capture_id) for (capture_id,) in connection.execute(
            "SELECT id FROM diagnosis_input_captures WHERE owner_kind = 'diagnosis_job'")]
    kept = {input_captures.digest(text) for text in roots}
    assert kept and packets
    # Exact exactly where a kept receipt holds the captured bytes (a physical request identical to its operation's
    # prompt included); every other packet, the snapshot-free side packets among them, reports missing.
    for packet in packets:
        assert (packet["request"]["state"] == "exact") is (packet["request"]["sha256"] in kept)
    assert any(packet["request"]["state"] == "exact" for packet in packets)


def test_a_snapshot_export_reports_every_entry_missing(tmp_path):
    paths, vault, repository = split_vault(tmp_path, seed=False, version=TAG)
    vault.config.diagnosis.history_mode = "snapshot"
    client = ProvenanceFake(activity=lambda root: ["cat INDEX.md"])
    submit(vault, repository, client, answer=SVD_WRONG, when=at(1))
    drain_jobs(vault, repository, client)
    with repository.connection() as connection:
        (capture_id,) = connection.execute(
            "SELECT id FROM diagnosis_input_captures WHERE purpose = 'diagnosis_export'").fetchone()
        packet = input_captures.packet_detail(connection, capture_id)
        frozen = input_captures.require(connection, capture_id)
    entries = [fragment for fragment in json.loads(frozen.fragments_json)
               if fragment.get("source_kind") == "snapshot_entry"]
    assert entries and len(packet["exports"]) == len(entries)
    assert all(entry["state"] == "missing" and entry["sha256"] for entry in packet["exports"])
