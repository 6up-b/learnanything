"""Evidence packets §7.3, step EP2 (the audit's P1): a manifest of what each routed model call was shown, over the
payload stores LearnLoop already keeps, read back with each payload's state; the router trace's per-option forecasts
read as prediction snapshots linked to it; the diagnoser's forecasts naming its frozen input.

A plan journey on the wide vault with the objective serving and both models answering (fakes: no model is called)."""

from __future__ import annotations

import json
from contextlib import closing
from datetime import UTC, datetime, timedelta

import pytest

from learnloop import provenance
from learnloop.algorithm_versions import DIAGNOSIS_INPUT_CAPTURE_ALGORITHM_VERSION as CAPTURE_TAG
from learnloop.algorithm_versions import LATEST_ALGORITHM_VERSION
from learnloop.db.connection import connect
from learnloop.db.migrate import apply_migrations
from learnloop.db.stores import input_captures, packets
from learnloop.db.stores.provenance import prune_old_decision_payloads
from learnloop.db.stores.router import prune_router_payloads
from learnloop.db.stores.write_provenance import Inputs, WriteRecord
from learnloop.daily_plan.engine import advance, build_plan
from learnloop.scheduling import prediction_snapshots as PS
from learnloop.scheduling.router_forecasts import option_forecasts

from tests.daily_plan_fakes import record_attempt
from tests.router_mixture_helpers import mixture_env
from tests.router_model_fakes import FakeDecider, FakeLLM, fake_runtime
from tests.ro4_objective_serving_helpers import policy_answer


def _journey(tmp_path, *, models=True):
    runtime = fake_runtime(decider=FakeDecider(), llm=FakeLLM(answer=policy_answer)) if models else fake_runtime()
    env = mixture_env(tmp_path, runtime, version=LATEST_ALGORITHM_VERSION)
    with provenance.trace_scope("TRACE_EP2"):
        build_plan(env, kind="normal", budget=25.0, remembered=25, minutes_source="chip")
        for _ in range(3):
            _record, step = advance(env, serve=True)
            if step is None or step["kind"] != "item":
                break
            env.clock.advance(2)
            record_attempt(env.repository, step["practice_item_id"], step["learning_object_id"], env.clock.now(),
                           session_id=env.session_id)
    return env


def _rows(env, sql, args=()):
    with closing(connect(env.repository.sqlite_path)) as connection:
        cursor = connection.execute(sql, args)
        names = [column[0] for column in cursor.description]
        return [dict(zip(names, row, strict=True)) for row in cursor.fetchall()]


def _packets(env):
    return _rows(env, "SELECT * FROM decision_records WHERE kind = 'packet' ORDER BY created_at, id")


@pytest.fixture(scope="module")
def routed(tmp_path_factory):
    return _journey(tmp_path_factory.mktemp("ep2"))


def test_each_routed_model_call_records_what_it_was_shown(routed):
    env = routed
    records = _packets(env)
    assert {record["decided_by"] for record in records} == {"router_decider", "router_llm"}
    for record in records:
        facts, versions = json.loads(record["facts_json"]), json.loads(record["versions_json"])
        parent = _rows(env, "SELECT kind, decided_by, detail_id FROM decision_records WHERE id = ?",
                       (record["parent_id"],))[0]
        # Under the model answer it fed, pointing at the decision whose payloads hold the bytes.
        assert parent["kind"] == "model_answer" and parent["decided_by"] == record["decided_by"]
        assert record["detail_table"] == "router_decisions" and record["detail_id"] == parent["detail_id"]
        assert facts["stages"] == {"offered": True, "sent": True, "answered": True}
        assert facts["cutoff"]["preset"] == "current" and versions["manifest"] == packets.MANIFEST_VERSION
        assert facts["sections"] and all(
            section["offered"] == section["kept"] + section["cut_by_bytes"] for section in facts["sections"].values())
        kept = [row for rows in facts["kept"].values() for row in rows]
        assert all(len(row["sha256"]) == 16 for row in kept)
        # The dispatched bytes match the recorded hash.
        stored = _rows(env, "SELECT content_json, content_text FROM router_decision_payloads "
                            "WHERE decision_id = ? AND kind = ?", (record["detail_id"], facts["request"]["kind"]))[0]
        sent = stored["content_text"] if stored["content_text"] is not None else packets.canonical(
            json.loads(stored["content_json"]))
        assert packets.sha256(sent) == facts["request"]["sha256"] == versions["request_sha256"]
        assert facts["request"]["bytes"] == len(sent.encode("utf-8"))
    llm = next(record for record in records if record["decided_by"] == "router_llm")
    assert set(json.loads(llm["facts_json"])["sections"]) and json.loads(llm["versions_json"])["evidence_hash"]


def test_no_manifest_carries_learner_or_item_text(routed):
    env = routed
    texts = [item.prompt for item in env.vault.practice_items.values() if item.prompt and len(item.prompt) > 12]
    texts += [row["learner_answer_md"] for row in _rows(env, "SELECT learner_answer_md FROM practice_attempts")
              if row["learner_answer_md"] and len(row["learner_answer_md"]) > 12]
    assert texts and _packets(env)
    for record in _packets(env):
        body = record["facts_json"] + record["versions_json"]
        assert not any(text in body for text in texts)
        assert not provenance.check_no_prose(provenance.DecisionRecord(
            kind="packet", status="chosen", facts=json.loads(record["facts_json"]),
            versions=json.loads(record["versions_json"])))


def test_as_recorded_reads_every_payload_exact_and_unchanged_by_later_corrections(routed):
    env = routed
    decision = _packets(env)[0]["detail_id"]
    with closing(connect(env.repository.sqlite_path)) as connection:
        before = packets.as_recorded(connection, decision, retention_days=365)
    assert len(before["packets"]) == 2
    for packet in before["packets"]:
        assert packet["manifest"] == packets.EXACT
        assert {payload["state"] for payload in packet["payloads"].values()} == {packets.EXACT}
    # A regrade, a held grade and a hypothesis's status change touch rows the manifest names, never the manifest.
    with closing(connect(env.repository.sqlite_path)) as connection:
        connection.execute("UPDATE practice_attempts SET correctness = 1.0 - coalesce(correctness, 0)")
        connection.execute("UPDATE practice_attempts SET manual_review_reason = 'held_for_review'")
        connection.commit()
        after = packets.as_recorded(connection, decision, retention_days=365)
    assert after == before
    # The same manifests from the plan block, a model answer or the packet record itself.
    parent = before["packets"][0]["parent_id"]
    with closing(connect(env.repository.sqlite_path)) as connection:
        block = connection.execute("SELECT parent_id FROM decision_records WHERE id = ?", (parent,)).fetchone()[0]
        assert packets.as_recorded(connection, block)["packets"] == packets.as_recorded(connection, decision)["packets"]
        one = packets.as_recorded(connection, before["packets"][0]["record_id"])["packets"]
    assert [packet["record_id"] for packet in one] == [before["packets"][0]["record_id"]]


def test_payloads_gone_read_pruned_after_retention_and_missing_inside_it(tmp_path):
    env = _journey(tmp_path)
    decision = _packets(env)[0]["detail_id"]
    with closing(connect(env.repository.sqlite_path)) as connection:
        prune_router_payloads(connection, before="9999-01-01T00:00:00Z")
        connection.commit()
        later = datetime.now(UTC) + timedelta(days=400)
        pruned = packets.as_recorded(connection, decision, retention_days=365, now=later)
        inside = packets.as_recorded(connection, decision, retention_days=365)
    assert {p["state"] for packet in pruned["packets"] for p in packet["payloads"].values()} == {packets.PRUNED}
    assert {(p["state"], p.get("reason")) for packet in inside["packets"] for p in packet["payloads"].values()} == {
        (packets.MISSING, "not_stored")}
    # A manifest whose facts retention cleared keeps the hashes its versions hold.
    record = _packets(env)[0]
    with closing(connect(env.repository.sqlite_path)) as connection:
        old = provenance.DecisionRecord(
            kind="packet", status="chosen", decided_by=record["decided_by"], facts=json.loads(record["facts_json"]),
            versions=json.loads(record["versions_json"]), detail_table="router_decisions",
            detail_id=record["detail_id"], created_at="2025-01-01T00:00:00+00:00")
        old_id = provenance.write(connection, old)
        connection.commit()
    assert prune_old_decision_payloads(env.repository, retention_days=365) >= 1
    with closing(connect(env.repository.sqlite_path)) as connection:
        read = packets.as_recorded(connection, old_id)["packets"]
    assert read[0]["manifest"] == packets.PRUNED and read[0]["facts"] is None
    assert read[0]["versions"]["request_sha256"] == json.loads(record["versions_json"])["request_sha256"]


def test_a_model_never_asked_reads_not_sent(tmp_path):
    env = _journey(tmp_path, models=False)
    # The Decider's card was built (offered) and no model was asked.
    assert {record["decided_by"] for record in _packets(env)} == {"router_decider"}
    for record in _packets(env):
        facts = json.loads(record["facts_json"])
        assert facts["stages"]["sent"] is False
        with closing(connect(env.repository.sqlite_path)) as connection:
            read = packets.as_recorded(connection, record["id"])["packets"][0]
        assert read["payloads"]["request"]["state"] == packets.NOT_SENT


def test_the_router_trace_forecasts_read_as_snapshots_linked_to_the_manifest(routed):
    env = routed
    traces = _rows(env, "SELECT decision_id, chosen_ref FROM router_objective_traces ORDER BY created_at, id")
    assert traces
    with closing(connect(env.repository.sqlite_path)) as connection:
        found = option_forecasts(connection, traces[0]["decision_id"])
        again = option_forecasts(connection, traces[0]["decision_id"])
        llm_packet = connection.execute(
            "SELECT id FROM decision_records WHERE kind = 'packet' AND decided_by = 'router_llm' AND detail_id = ?",
            (traces[0]["decision_id"],)).fetchone()
    assert found and found == again
    assert {entry["lag_days"] for entry in found} == {1, 7, 30}
    assert {entry["option"] for entry in found if entry["scored"]} <= {traces[0]["chosen_ref"]}
    for entry in found:
        snapshot = entry["snapshot"]
        assert snapshot["schema"] == PS.SNAPSHOT_SCHEMA
        assert snapshot["manifest"]["packet_record_id"] == (llm_packet[0] if llm_packet else None)
        assert snapshot["target"]["target_hash"].startswith("sha256:")
        assert entry["forecast"]["distribution"]["outcomes"]["event"] == entry["forecast"]["p"]
    # No receipt was written for them.
    assert not _rows(env, "SELECT id FROM forecast_receipts WHERE forecaster = 'router_llm'")


def _capture(connection, request):
    capture = input_captures.Capture.build(
        owner_kind="diagnosis_job", owner_id="job", owner_revision="r", purpose="diagnosis",
        basis="captured_at_context_build", algorithm_version=CAPTURE_TAG, builder_version="b", prompt_version="p",
        cutoff={"policy": "history_v1"}, fragments=[{"id": "request", "sha256": input_captures.digest(request),
                                                    "bytes": len(request.encode("utf-8"))}],
        dependencies={"nodes": [], "edges": []}, record=WriteRecord(Inputs.of(answers={"att": "acv"})),
        rendering={"request": {"sha256": input_captures.digest(request), "bytes": len(request.encode("utf-8")),
                               "payload_state": "missing"}})
    input_captures.insert(connection, capture, recorded_at="now")
    return capture.id


def test_a_diagnosis_input_reads_through_its_capture_with_no_second_record(tmp_path):
    path = tmp_path / "s.sqlite"
    apply_migrations(path)
    with connect(path) as connection:
        capture_id = _capture(connection, "Diagnose this answer.")
        read = packets.as_recorded(connection, capture_id)
        records = connection.execute("SELECT COUNT(*) FROM decision_records").fetchone()[0]
    assert read["packets"] == [] and records == 0
    assert read["captures"][0]["detail_id"] == capture_id and read["captures"][0]["request"]["state"] == "missing"


def test_a_snapshot_names_its_manifest_only_when_stated():
    from learnloop.diagnosis.forecast_receipts import diagnosis_receipts  # noqa: F401 - the producer that states it
    from learnloop.scheduling.forecast_receipts import ForecastReceipt

    base = dict(receipt_key="k", kind="item_unassisted_success", forecaster="f", forecaster_version="v",
                scope="item", decision_kind="serve", binding_kind="none", event="e", forecast={"p": 0.4},
                inputs={}, parameters={}, versions={}, inputs_as_of=None, p=0.4,
                columns={"censor_reason": "test", "learning_object_id": "lo"})
    plain = ForecastReceipt(**base)
    named = ForecastReceipt(**base, snapshot=PS.SnapshotParts(manifest={"detail_table": "diagnosis_input_captures",
                                                                         "detail_id": "cap"}))
    _forecast, plain_versions = PS.receipt_bodies(plain, "2026-10-12T09:00:00Z", "2026-10-12T09:00:00Z")
    _forecast, named_versions = PS.receipt_bodies(named, "2026-10-12T09:00:00Z", "2026-10-12T09:00:00Z")
    assert "manifest" not in plain_versions["snapshot"]
    assert named_versions["snapshot"]["manifest"] == {"detail_table": "diagnosis_input_captures", "detail_id": "cap"}
    assert {key: value for key, value in named_versions["snapshot"].items() if key != "manifest"} == plain_versions[
        "snapshot"]
