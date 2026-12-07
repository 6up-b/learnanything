"""Evidence packets EP2: the router's request builders send exactly what they sent before their inventories were added.

Written and run against the builders before they reported any counts: each route's stored payloads and cards (both
models' requests and raw answers, the card), under a frozen clock and counting id streams, pinned as a sha256 (minted
ids by order of appearance)."""

from __future__ import annotations

import json

import pytest

from tests.ad23_contract_helpers import _deterministic
from tests.packet_route_helpers import ROUTES, packets, payload_digest, request_bytes, rows, run_route

DIGESTS = {
    "objective_block": "bf9d0fd982d49296e1b0b0e321e105980e1ca6e98b7a79b225d0e87a3ae120c2",
    "r2_block": "8cdcd53887810c9927930316261822ac5c88708de34bb711dc3a5358e9865e18",
    "r2_restraint": "45a1aaf95ab2a4f009cededa520c86bf78d8a3ea1c67e633b7b3889c7a28c80c",
    "objective_interrupt": "bed2901e51984f45f1ff75b8198c77bcc8c28d40ab31c141f1235be150321e8b",
}


@pytest.mark.parametrize("route", ROUTES)
def test_every_route_sends_the_bytes_it_sent(tmp_path, monkeypatch, route):
    _deterministic(monkeypatch)
    env = run_route(tmp_path, route)
    kinds = {row["kind"] for row in request_bytes(env)}
    # Both models were asked on the route, so both requests are in what is pinned.
    assert {"decider_request", "llm_request"} <= kinds
    kind = "plan_interrupt" if route.endswith(("restraint", "interrupt")) else "plan_block"
    asked = rows(env, "SELECT p.kind FROM router_decision_payloads p JOIN router_decisions d ON d.id = p.decision_id "
                      "WHERE d.decision_kind = ?", (kind,))
    assert {"decider_request", "llm_request"} <= {row["kind"] for row in asked}
    assert payload_digest(env) == DIGESTS[route]
    # And each of the route's two calls now carries its inventory (added after the digests were pinned): the
    # card's rows and the text state as sent, or the action model's own card; never "unavailable".
    decisions = {row["id"] for row in rows(env, "SELECT id FROM router_decisions WHERE decision_kind = ?", (kind,))}
    found = [record for record in packets(env) if record["detail_id"] in decisions]
    assert {record["decided_by"] for record in found} == {"router_decider", "router_llm"}
    for record in found:
        inventory = json.loads(record["versions_json"])["core"]["inventory"]
        assert "unavailable" not in inventory and inventory["sections"]
        if inventory["source"] == "learner_state_card":
            assert inventory["state_blocks"] and inventory["kept"]
