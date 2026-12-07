"""Evidence packets EP2, second fix round: a packet claims only what the router layer sees.

The router starts operations (a call into a provider); it never sees the provider's physical requests, its internal
JSON repair or an input-limit rejection before HTTP. So a packet names operations, says ``not_attempted`` only for a
refusal before any operation started, ``unknown`` where it cannot tell (never "not sent"), and calls the stored request
the ``prepared`` prompt, never an exact copy of what went over the wire. Preparing a packet can never fail the
learner's action; the workflow follow-up's own writer persists its packets; a learning object's inventory row is named
by its key."""

from __future__ import annotations

import json
import threading
from contextlib import closing

import pytest

from learnloop.ai.errors import AIInvalidOutput
from learnloop.daily_plan.engine import advance, build_plan
from learnloop.db.connection import connect
from learnloop.db.stores import packets

from tests.ad23_contract_helpers import _deterministic
from tests.packet_route_helpers import (
    SurrogateDecider, packets as packet_rows, records_through_one_more, rows, run_route, runtime as route_runtime,
    workflow_journey,
)
from tests.ro4_objective_serving_helpers import policy_answer
from tests.router_mixture_helpers import B, mixture_env
from tests.router_model_fakes import FakeDecider, FakeLLM, fake_runtime, first_option, seed_with_first_uniform
from tests.router_g4_restraint_helpers import PAST_THE_FLOOR


def _core(record):
    return json.loads(record["versions_json"])["core"]


def _read(env, target):
    with closing(connect(env.repository.sqlite_path)) as connection:
        return packets.as_recorded(connection, target, retention_days=365)


def _requests(env):
    return {record["decided_by"]: _read(env, record["id"])["packets"][0]["payloads"]["request"]
            for record in packet_rows(env)}


# -- N1: an operation still out at the decision ----------------------------------------------------------------


def test_a_call_still_out_at_the_decision_reads_attempted_and_pending_never_not_sent(tmp_path):
    gate = threading.Event()
    try:
        runtime = fake_runtime(decider=FakeDecider(gate=gate), llm=FakeLLM(gate=gate), inline=False)
        env = mixture_env(tmp_path, runtime, version=B,
                          toml="[router]\ntimeout_seconds = 0.2\nprefetch_timeout_seconds = 0.4\n")
        build_plan(env, kind="normal", budget=25.0, remembered=25, minutes_source="chip")
        advance(env, serve=True)
    finally:
        gate.set()
    found = packet_rows(env)
    assert {record["decided_by"] for record in found} == {"router_decider", "router_llm"}
    for record in found:
        operations = _core(record)["operations"]
        assert operations["state"] == "attempted" and operations["outcome"] == "pending"
        request = _read(env, record["id"])["packets"][0]["payloads"]["request"]
        assert request["state"] != packets.NOT_SENT


# -- N2: the prepared prompt, never an exact copy of what was sent ---------------------------------------------


def test_an_answered_call_claims_its_prepared_prompt_never_an_exact_one(tmp_path):
    env = run_route(tmp_path, "objective_block")
    for record in packet_rows(env):
        core = _core(record)
        assert core["operations"]["state"] == "attempted" and core["operations"]["outcome"] == "answered"
        assert core["operations"]["caveat"] == "provider_may_repair_or_retry_internally"
        request = _read(env, record["id"])["packets"][0]["payloads"]["request"]
        assert request["state"] == packets.PREPARED and "exact" not in json.dumps(request)


def test_a_chat_answer_the_provider_could_not_repair_claims_nothing_sent_or_exact(tmp_path):
    def unrepaired(**kwargs):
        error = AIInvalidOutput("fake_llm returned invalid LLMChoice JSON")
        return route_runtime(llm_error=error, **kwargs)

    env = run_route(tmp_path, "objective_block", runtime_factory=unrepaired)
    llm = next(record for record in packet_rows(env) if record["decided_by"] == "router_llm")
    operations = _core(llm)["operations"]
    assert (operations["state"], operations["outcome"]) == ("attempted", "failed")
    request = _read(env, llm["id"])["packets"][0]["payloads"]["request"]
    assert request["state"] not in (packets.NOT_SENT, "exact") and "exact" not in json.dumps(request)


def test_a_decider_input_limit_rejection_reads_attempted_and_failed_with_no_sent_claim(tmp_path):
    def factory(**kwargs):
        return fake_runtime(decider=FakeDecider(
            error=ValueError("Decision state exceeds the model's input limit; shorten it before paying")),
            llm=FakeLLM(answer=policy_answer))

    env = run_route(tmp_path, "objective_block", runtime_factory=factory)
    decider = next(record for record in packet_rows(env) if record["decided_by"] == "router_decider")
    operations = _core(decider)["operations"]
    assert (operations["state"], operations["outcome"], operations["produced_by"]) == ("attempted", "failed", None)
    payloads = _read(env, decider["id"])["packets"][0]["payloads"]
    assert payloads["request"]["state"] not in (packets.NOT_SENT, "exact")
    assert payloads["response"]["state"] == packets.NO_ANSWER
    assert "sent" not in json.dumps(operations)


def test_only_a_refusal_before_any_operation_reads_not_sent(tmp_path):
    def unreachable(**kwargs):
        runtime = fake_runtime(decider=FakeDecider(), llm=FakeLLM(answer=policy_answer))
        runtime.models.decider_reachable = lambda client: (False, "down")
        return runtime

    env = run_route(tmp_path, "objective_block", runtime_factory=unreachable)
    decider = next(record for record in packet_rows(env) if record["decided_by"] == "router_decider")
    operations = _core(decider)["operations"]
    assert (operations["state"], operations["reason"], operations["operations"]) == (
        "not_attempted", "unreachable", [])
    request = _read(env, decider["id"])["packets"][0]["payloads"]["request"]
    assert request["state"] == packets.NOT_SENT and request["prepared"]["state"] == packets.PREPARED


# -- N3: preparing a packet never fails the learner's action ---------------------------------------------------


def _surrogate_runtime(**kwargs):
    if kwargs.get("followup"):
        return fake_runtime(decider=SurrogateDecider(choice=first_option, p_yes=1.0),
                            llm=FakeLLM(answer=policy_answer), seed=seed_with_first_uniform(at_least=PAST_THE_FLOOR))
    return fake_runtime(decider=SurrogateDecider(), llm=FakeLLM(answer=policy_answer))


@pytest.mark.parametrize("route", ["r2_restraint", "objective_block"])
def test_an_unencodable_answer_drops_only_that_calls_packet(tmp_path, monkeypatch, route):
    _deterministic(monkeypatch)
    env = run_route(tmp_path, route, runtime_factory=_surrogate_runtime)
    # The learner's action went through and the decision is the chooser's, not the rule's fallback after an error.
    kind = "plan_interrupt" if route == "r2_restraint" else "plan_block"
    decided = rows(env, "SELECT status, rule FROM decision_records WHERE kind = ?", (kind,))
    assert decided and all(row["rule"] != "chooser_error" and row["status"] != "fallback" for row in decided)
    found = packet_rows(env)
    assert found and all(record["decided_by"] == "router_llm" for record in found)
    assert rows(env, "SELECT id FROM decision_records WHERE kind = 'model_answer' AND decided_by = 'router_decider'")


# -- N4: the workflow follow-up's writer -----------------------------------------------------------------------


def test_the_workflow_followup_persists_its_packets_under_its_gate_record(tmp_path, monkeypatch):
    _deterministic(monkeypatch)
    env, logged = workflow_journey(tmp_path)
    assert logged.decision_id
    gate = rows(env, "SELECT id FROM decision_records WHERE kind = 'followup_gate'")
    assert len(gate) == 1
    found = _read(env, logged.decision_id)["packets"]
    assert {packet["decided_by"] for packet in found} == {"router_decider", "router_llm"}
    assert {packet["parent_id"] for packet in found} == {gate[0]["id"]}
    assert {packet["record_id"] for packet in found} == {
        packets.packet_id(gate[0]["id"], call) for call in ("decider", "llm")}


def test_the_workflow_followups_packets_move_no_other_record(tmp_path, monkeypatch):
    # No enclosing trace scope (the workflow's own API), and one more record after the packets: its id and trace show
    # whether the packets drew anything from the records' stream.
    def records(on: bool, where):
        with monkeypatch.context() as mp:
            _deterministic(mp)
            if not on:
                mp.setattr(packets, "router_packet", lambda *args, **kwargs: None)
            env, _logged = workflow_journey(where)
            return env, *records_through_one_more(env)

    env, with_packets, differ = records(True, tmp_path / "on")
    _env, without, _ = records(False, tmp_path / "off")
    assert packet_rows(env) and with_packets == without
    # Each packet shares its gate record's trace.
    assert differ == []


def test_untraced_mid_block_packets_move_no_other_record(tmp_path, monkeypatch):
    def records(on: bool, where):
        with monkeypatch.context() as mp:
            _deterministic(mp)
            if not on:
                mp.setattr(packets, "router_packet", lambda *args, **kwargs: None)
            env = run_route(where, "r2_restraint", traced=False)
            return env, *records_through_one_more(env)

    env, with_packets, differ = records(True, tmp_path / "on")
    _env, without, _ = records(False, tmp_path / "off")
    assert packet_rows(env) and with_packets == without and differ == []


# -- N5: a learning object's row is named by its key -----------------------------------------------------------


def test_a_learning_objects_inventory_row_carries_its_key(tmp_path):
    env = run_route(tmp_path, "r2_block")
    decider = next(record for record in packet_rows(env) if record["decided_by"] == "router_decider")
    kept = _core(decider)["inventory"]["kept"]["learning_objects"]
    assert kept and all(row["id"] for row in kept)
    card = json.loads(rows(env, "SELECT content_json FROM router_decision_payloads WHERE kind = 'card' "
                                "AND decision_id = ?", (decider["detail_id"],))[0]["content_json"])
    keys = sorted(card["learning_objects"])
    assert [row["id"] for row in kept] == keys
    assert kept[0]["sha256"] == packets.sha256(packets.canonical(card["learning_objects"][keys[0]]))[:16]
