"""Evidence packets EP2: the router's request builders send exactly what they sent before their inventories were added.

Written and run against the builders before they reported any counts: each route's stored payloads and cards (both
models' requests and raw answers, the card), under a frozen clock and counting id streams, pinned as a sha256 (minted
ids by order of appearance)."""

from __future__ import annotations

import json

import pytest

from tests.ad23_contract_helpers import _deterministic
from tests.packet_route_helpers import ROUTES, packets, payload_digest, request_bytes, rows, run_route

# The objective routes run at the newest algorithm version, which each stored card records in
# ``decision.algorithm_version``, so their digests move with every tag; the R2 routes run at a pinned version. Re-pinned
# at mvp-0.86 (reveal adjudication): that field is the only byte that moved, the models' requests and answers are
# unchanged, and main without the packet code produces these same digests. Re-pinned at mvp-0.87 (teacher TE8a's open
# lessons): the routes' normalized payloads dumped from this test on main a60fd8ead7 and on the merge are equal once
# that field's "mvp-0.87" (once in objective_block, twice in objective_interrupt) reads "mvp-0.86"; nothing else moved.
# The R2 routes' pinned version predates the difficulty label's retirement, and no vault is opened there any longer:
# their digests were re-pinned when the label's code left. Only the predicted-success values of the two topics with
# authored labels moved (in both models' requests and the stored cards); main's code with the label not read sends
# these same bytes, so the builders are unchanged. The objective routes, at the newest version, did not move.
DIGESTS = {
    "objective_block": "6707c64b6de60a77a431d21fac3fa2eda23849c0904970d13036da6a6e8c6d19",
    "r2_block": "d5be93c7cc74ea7600482fb39090620389fbce81b83f9f1ccf1112887d5fc274",
    "r2_restraint": "760bca2045d0a9c6dafe36bac7477bf133d367dfdcfd16c7f30aa97158d7fd77",
    "objective_interrupt": "7998005fb794f7b0259c2a7884afc3efb64203fe3cef71ffe3718034a337529d",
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
