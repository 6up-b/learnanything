"""Evidence packets §7.3, step EP2 (the audit's P1): a manifest of what each routed model call was shown and what
reached its transport, over the payload stores LearnLoop already keeps, read back with each payload's state; the
router trace's per-option forecasts read as prediction snapshots linked to it; the diagnoser's forecasts naming its
frozen input. Router journeys with fake models (no model is called)."""

from __future__ import annotations

import json
from contextlib import closing
from datetime import UTC, datetime, timedelta

import pytest

from learnloop import provenance
from learnloop.algorithm_versions import DIAGNOSIS_INPUT_CAPTURE_ALGORITHM_VERSION as CAPTURE_TAG
from learnloop.daily_plan.router_runtime import SpendRefused
from learnloop.db.connection import connect
from learnloop.db.migrate import apply_migrations
from learnloop.db.stores import input_captures, packets
from learnloop.db.stores.provenance import prune_old_decision_payloads
from learnloop.db.stores.router import prune_router_payloads
from learnloop.db.stores.write_provenance import Inputs, WriteRecord
from learnloop.router.card import MARKS_SECTION, CardInputs, build_card
from learnloop.scheduling import prediction_snapshots as PS
from learnloop.scheduling.router_forecasts import option_forecasts

from tests.ad23_contract_helpers import _deterministic
from tests.packet_route_helpers import packets as packet_rows, rows, run_route
from tests.ro4_objective_serving_helpers import policy_answer
from tests.router_model_fakes import FakeDecider, FakeLLM, fake_runtime


def _core(record):
    return json.loads(record["versions_json"])["core"]


def _read(env, target, **kwargs):
    with closing(connect(env.repository.sqlite_path)) as connection:
        return packets.as_recorded(connection, target, **kwargs)


@pytest.fixture(scope="module")
def routed(tmp_path_factory):
    return run_route(tmp_path_factory.mktemp("ep2"), "objective_block")


# -- the core and where it sits --------------------------------------------------------------------------------


def test_each_routed_model_call_records_what_it_was_shown_under_the_answer_it_fed(routed):
    env = routed
    records = packet_rows(env)
    assert {record["decided_by"] for record in records} == {"router_decider", "router_llm"}
    for record in records:
        core = _core(record)
        parent = rows(env, "SELECT id, kind, decided_by, detail_id FROM decision_records WHERE id = ?",
                      (record["parent_id"],))[0]
        assert parent["kind"] == "model_answer" and parent["decided_by"] == record["decided_by"]
        # The packet's id is its answer's, derived: nothing drawn from the records' id stream.
        assert record["id"] == packets.packet_id(parent["id"])
        assert record["detail_table"] == "router_decisions" and record["detail_id"] == parent["detail_id"]
        known = core["operations"]
        assert (known["state"], known["outcome"]) == (packets.ATTEMPTED, "answered")
        assert core["cutoff"]["preset"] == "current"
        assert json.loads(record["facts_json"]) == {"call": core["call"], "operations": "attempted",
                                                    "core": "versions"}
        # The stored request is the prepared prompt of the operation that answered.
        stored = rows(env, "SELECT content_json, content_text FROM router_decision_payloads "
                           "WHERE decision_id = ? AND kind = ?", (record["detail_id"], core["request"]["kind"]))[0]
        prepared = stored["content_text"] if stored["content_text"] is not None else packets.canonical(
            json.loads(stored["content_json"]))
        assert packets.sha256(prepared) == core["request"]["sha256"] == known["operations"][0]["prepared"]["sha256"]
        assert known["produced_by"] == 0
    llm = next(_core(record) for record in records if record["decided_by"] == "router_llm")
    # On the objective block path the action model reads its own card: its history sections, inventoried.
    assert llm["inventory"]["source"] == "objective_card" and llm["inventory"]["sections"]
    assert all(section["offered"] == section["kept"] + section["rows_removed"]
               for section in llm["inventory"]["sections"].values())


# Every evidence route's two calls carry their inventory: checked in tests/test_ep2_route_requests.py, on the very
# journeys whose bytes it pins (their draws are pinned by that test's node).


def test_no_manifest_carries_learner_or_item_text(routed):
    env = routed
    texts = [item.prompt for item in env.vault.practice_items.values() if item.prompt and len(item.prompt) > 12]
    texts += [row["learner_answer_md"] for row in rows(env, "SELECT learner_answer_md FROM practice_attempts")
              if row["learner_answer_md"] and len(row["learner_answer_md"]) > 12]
    assert texts and packet_rows(env)
    for record in packet_rows(env):
        body = record["facts_json"] + record["versions_json"]
        assert not any(text in body for text in texts)


# -- the Decider card's counts, before the trim ----------------------------------------------------------------


def _card_inputs(work: int, *, marks: int = 0, confidence: int = 0) -> CardInputs:
    text = "x" * 400
    entries = [{"attempt_id": f"a{index}", "at": f"2026-10-{(index % 28) + 1:02d}T09:00:00Z",
                "learning_object_id": "lo", "topic": "Bases", "kind": "short_answer",
                "result": "correct" if index % 2 else "incorrect", "hints_used": 0, "key_status": None,
                "stem": text, "answer": text} for index in range(work)]
    return CardInputs(
        decision={"surface": "daily_plan", "decided_at": "2026-10-12T09:00:00Z"},
        session={"plan_kind": "normal", "minutes_left": 10, "minutes_budget": 25},
        candidates=[{"ref": "maintain:1", "kind": "maintain", "est_minutes": 4, "topics": ["Bases"],
                     "reversible": True, "reason_code": "review"}],
        learning_objects={"lo": {"title": "Bases", "status": "demonstrated", "evidence": {"graded": 3}}},
        interaction_7d={"attempts": 3}, unknowns=["never tested: Spans"], recent_work=entries,
        evidence_sections={MARKS_SECTION: [{"mark": "this is my gap", "statement": "y" * 200}
                                           for _ in range(marks)]} if marks else {},
        confidence_7d={"lo": [{"attempt_id": f"c{index}", "at": f"2026-10-0{1 + index % 8}T09:00:00Z",
                               "tap": 3} for index in range(confidence)]} if confidence else {},
    )


def test_the_decider_cards_counts_are_taken_before_the_trim_with_its_removal_events():
    card = build_card(_card_inputs(40, marks=3, confidence=6), token_budget=2_500)
    inventory = card.inventory
    recent = inventory["sections"]["recent_work"]
    assert recent["offered"] == 40 and recent["kept"] < 40
    assert recent["rows_removed"] == 40 - recent["kept"]
    assert recent["rows_removed"] == (inventory["events"].get("dropped_successes", 0)
                                      + inventory["events"].get("dropped_attempts", 0))
    # Excerpts stripped are rows kept with their stem and answer cut, counted apart.
    assert inventory["excerpts_stripped"]["recent_work"] == inventory["events"].get("dropped_excerpts", 0)
    # A section removed whole is still listed, with kept 0; a topic-keyed list counts every topic's rows.
    assert inventory["sections"][f"evidence_sections.{MARKS_SECTION}"] == {
        "offered": 3, "kept": 0, "rows_removed": 3, "section_removed": True}
    assert inventory["sections"]["confidence_7d"]["offered"] == 6
    # The counts never reach the card's bytes or its hash.
    assert "inventory" not in card.json and card.payload()["inventory"] == dict(inventory)
    untrimmed = build_card(_card_inputs(2), token_budget=100_000).inventory
    assert untrimmed["sections"]["recent_work"] == {"offered": 2, "kept": 2, "rows_removed": 0,
                                                    "section_removed": False}


# -- operations: what the router layer saw ---------------------------------------------------------------------


def test_a_refusal_before_any_operation_reads_not_sent_and_one_inside_does_not(tmp_path):
    def refusing(**kwargs):
        runtime = fake_runtime(decider=FakeDecider(), llm=FakeLLM(answer=policy_answer, error=SpendRefused("cap")))
        runtime.models.decider_reachable = lambda client: (False, "down")
        return runtime

    env = run_route(tmp_path, "objective_block", runtime_factory=refusing)
    found = {record["decided_by"]: record for record in packet_rows(env)}
    decider, llm = _core(found["router_decider"])["operations"], _core(found["router_llm"])["operations"]
    assert (decider["state"], decider["reason"], decider["operations"]) == (packets.NOT_ATTEMPTED, "unreachable", [])
    read = _read(env, found["router_decider"]["id"], retention_days=365)["packets"][0]["payloads"]
    assert read["request"]["state"] == packets.NOT_SENT and read["request"]["prepared"]["state"] == packets.PREPARED
    # The daily guard refused inside the operation: whether the provider had sent anything first is not seen.
    assert (llm["state"], llm["outcome"], [op["refusal"] for op in llm["operations"]]) == (
        packets.ATTEMPTED, "failed", ["budget"])
    read = _read(env, found["router_llm"]["id"], retention_days=365)["packets"][0]["payloads"]
    assert read["request"]["state"] == packets.PREPARED and read["request"]["answered"] is False
    assert read["response"]["state"] == packets.NO_ANSWER


def test_a_corrected_answer_names_the_operation_that_produced_it(tmp_path):
    calls = []

    def answer(request):
        calls.append(request.prompt)
        valid = policy_answer(request)
        if len(calls) == 1 and "options" in valid:
            # Schema-valid, but one option missing: the contract asks once more.
            return {**valid, "options": valid["options"][1:]}
        return valid

    def corrected(**kwargs):
        return fake_runtime(decider=FakeDecider(), llm=FakeLLM(answer=answer))

    env = run_route(tmp_path, "objective_block", runtime_factory=corrected)
    llm = next(record for record in packet_rows(env) if record["decided_by"] == "router_llm"
               and len(_core(record)["operations"]["operations"]) > 1)
    known = _core(llm)["operations"]
    assert [(op["ordinal"], op["outcome"]) for op in known["operations"]] == [(0, "rejected"), (1, "answered")]
    assert known["operations"][1]["correcting"] and known["produced_by"] == 1
    assert known["operations"][0]["prepared"]["sha256"] != known["operations"][1]["prepared"]["sha256"]
    request = _read(env, llm["id"], retention_days=365)["packets"][0]["payloads"]["request"]
    # The stored request is the first operation's prompt; the answer came from the correction, whose prompt no store
    # keeps.
    assert (request["state"], request["reason"], request["operation"], request["retained_operation"]) == (
        packets.MISSING, "operation_prompt_not_retained", 1, 0)
    assert request["retained"]["state"] == packets.PREPARED


# -- reading back ----------------------------------------------------------------------------------------------


def test_as_recorded_reads_every_payload_and_is_unchanged_by_later_corrections(routed):
    env = routed
    decision = packet_rows(env)[0]["detail_id"]
    before = _read(env, decision, retention_days=365)
    assert len(before["packets"]) == 2
    for packet in before["packets"]:
        assert packet["summary"] == packets.STORED and packet["manifest"] == packets.MANIFEST_VERSION
        assert (packet["payloads"]["request"]["state"], packet["payloads"]["response"]["state"]) == (
            packets.PREPARED, packets.STORED)
    with closing(connect(env.repository.sqlite_path)) as connection:
        connection.execute("UPDATE practice_attempts SET correctness = 1.0 - coalesce(correctness, 0)")
        connection.execute("UPDATE practice_attempts SET manual_review_reason = 'held_for_review'")
        connection.commit()
    assert _read(env, decision, retention_days=365) == before
    parent = before["packets"][0]["parent_id"]
    block = rows(env, "SELECT parent_id FROM decision_records WHERE id = ?", (parent,))[0]["parent_id"]
    assert _read(env, block)["packets"] == _read(env, decision)["packets"]
    assert [packet["record_id"] for packet in _read(env, before["packets"][0]["record_id"])["packets"]] == [
        before["packets"][0]["record_id"]]


def test_retention_prunes_only_bytes_and_the_manifest_core_stays(tmp_path):
    def unreachable_decider(**kwargs):
        runtime = fake_runtime(decider=FakeDecider(), llm=FakeLLM(answer=policy_answer))
        runtime.models.decider_reachable = lambda client: (False, "down")
        return runtime

    env = run_route(tmp_path, "objective_block", runtime_factory=unreachable_decider)
    found = {record["decided_by"]: record for record in packet_rows(env)}
    decision = found["router_llm"]["detail_id"]
    with closing(connect(env.repository.sqlite_path)) as connection:
        prune_router_payloads(connection, before="9999-01-01T00:00:00Z")
        connection.commit()
    later = datetime.now(UTC) + timedelta(days=400)
    inside = {packet["decided_by"]: packet for packet in _read(env, decision, retention_days=365)["packets"]}
    after = {packet["decided_by"]: packet for packet in _read(env, decision, retention_days=365, now=later)["packets"]}
    assert (after["router_llm"]["payloads"]["request"]["state"],
            after["router_llm"]["payloads"]["response"]["state"]) == (packets.PRUNED, packets.PRUNED)
    assert (inside["router_llm"]["payloads"]["request"]["state"],
            inside["router_llm"]["payloads"]["request"]["reason"]) == (packets.MISSING, "not_stored")
    # A call no operation was started for stays not_sent after the window too.
    assert after["router_decider"]["payloads"]["request"]["state"] == packets.NOT_SENT
    # A manifest whose facts retention cleared keeps its whole core.
    record = found["router_llm"]
    with closing(connect(env.repository.sqlite_path)) as connection:
        old_id = provenance.write(connection, provenance.DecisionRecord(
            kind="packet", status="chosen", decided_by=record["decided_by"], facts=json.loads(record["facts_json"]),
            versions=json.loads(record["versions_json"]), detail_table="router_decisions",
            detail_id=record["detail_id"], created_at="2025-01-01T00:00:00+00:00"))
        connection.commit()
    assert prune_old_decision_payloads(env.repository, retention_days=365) >= 1
    read = _read(env, old_id)["packets"][0]
    assert read["summary"] == packets.PRUNED and read["core"] == _core(record)
    assert read["core"]["inventory"]["kept"] and read["core"]["operations"]["operations"]
    assert read["payloads"]["request"]["state"] == packets.PRUNED


# -- identity: packets take nothing from the records' stream ---------------------------------------------------


def _journey_records(tmp_path, monkeypatch, *, packets_on: bool):
    with monkeypatch.context() as mp:
        _deterministic(mp)
        if not packets_on:
            mp.setattr(packets, "router_packet", lambda *args, **kwargs: None)
        env = run_route(tmp_path, "objective_block")
    return [(row["id"], row["kind"], row["parent_id"], row["trace_id"], row["decided_by"], row["status"])
            for row in rows(env, "SELECT * FROM decision_records WHERE kind != 'packet' ORDER BY rowid")]


def test_writing_packets_moves_no_other_records_id_or_order(tmp_path, monkeypatch):
    without = _journey_records(tmp_path / "without", monkeypatch, packets_on=False)
    with_packets = _journey_records(tmp_path / "with", monkeypatch, packets_on=True)
    assert without and with_packets == without


def test_a_packet_that_cannot_be_built_never_fails_the_learners_action(tmp_path, monkeypatch):
    def broken(*args, **kwargs):
        raise RuntimeError("planted")

    monkeypatch.setattr(packets, "router_packet", broken)
    env = run_route(tmp_path, "objective_block")
    assert packet_rows(env) == []
    assert rows(env, "SELECT id FROM decision_records WHERE kind = 'model_answer'")
    assert rows(env, "SELECT id FROM practice_attempts")


# -- the trace adapter, captures and snapshots -----------------------------------------------------------------


def test_the_router_trace_forecasts_read_as_snapshots_linked_to_the_manifest(routed):
    env = routed
    traces = rows(env, "SELECT decision_id, chosen_ref FROM router_objective_traces ORDER BY created_at, id")
    assert traces
    with closing(connect(env.repository.sqlite_path)) as connection:
        found = option_forecasts(connection, traces[0]["decision_id"])
        again = option_forecasts(connection, traces[0]["decision_id"])
        llm_packet = connection.execute(
            "SELECT id FROM decision_records WHERE kind = 'packet' AND decided_by = 'router_llm' AND detail_id = ?",
            (traces[0]["decision_id"],)).fetchone()
    assert found and found == again and llm_packet is not None
    assert {entry["lag_days"] for entry in found} == {1, 7, 30}
    assert {entry["option"] for entry in found if entry["scored"]} <= {traces[0]["chosen_ref"]}
    for entry in found:
        snapshot = entry["snapshot"]
        assert snapshot["schema"] == PS.SNAPSHOT_SCHEMA
        assert snapshot["manifest"]["packet_record_id"] == llm_packet[0]
        assert snapshot["target"]["target_hash"].startswith("sha256:")
        assert entry["forecast"]["distribution"]["outcomes"]["event"] == entry["forecast"]["p"]
    assert not rows(env, "SELECT id FROM forecast_receipts WHERE forecaster = 'router_llm'")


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
