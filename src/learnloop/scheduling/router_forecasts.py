"""The router objective's per-option forecasts as prediction snapshots, read from the trace (evidence packets §7.7.3
item 3, step EP2).

The LLM policy forecasts, for each option, cold success on the option's main topic 1, 7 and 30 days after the block
(``router.requests.POLICY_LAGS``), and the objective trace already freezes those numbers with the decision
(``router_objective_traces``, ``candidates[ref].sensors.llm_forecast``). This adapter reads them back in the
prediction snapshot's shape (``scheduling.prediction_snapshots``): cutoff, target with its pinned hash, distribution,
provenance, and the reference to the decision's packet manifest. **No second write**: nothing here stores a receipt.

What stays apart, labelled: the forecasts are not the choice probabilities, the mixture's propensities, the
rollouts' values or the numeric policy's ``p_cold_7`` (those keep their own trace fields); and one realized block
resolves only the option taken (``scored``), the others' forecasts are counterfactual (``scored: false``).
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from learnloop.db.evidence_cutoff import Cutoff
from learnloop.db.prediction_target import MEMBER_LEARNING_OBJECT, PredictionTarget, TargetMember
from learnloop.db.stores import packets
from learnloop.db.stores.router_objective import trace as stored_trace
from learnloop.router import requests as rq
from learnloop.scheduling.prediction_snapshots import SNAPSHOT_SCHEMA, UNVERSIONED, binary_distribution

KIND = "router_option_cold_success"
EVENT = "cold_success_on_main_topic"
#: Nothing resolves these forecasts yet: the resolver is named unversioned rather than invented (as the snapshot
#: writer names a derived target's).
RESOLVER = f"router_option_forecast@{UNVERSIONED}"


def _packet(connection: Any, decision_id: str) -> str | None:
    row = connection.execute(
        "SELECT id FROM decision_records WHERE kind = ? AND detail_table = ? AND detail_id = ? AND decided_by = ? "
        "ORDER BY created_at, id LIMIT 1",
        (packets.KIND, packets.ROUTER_DECISIONS, decision_id, "router_llm")).fetchone()
    return str(row[0]) if row is not None else None


def option_forecasts(connection: Any, decision_id: str) -> list[dict[str, Any]]:
    """One snapshot per option and lag the decision's trace holds a forecast for; empty with no trace or none.
    ``decision_id``: the router decision (``router_decisions.id``, the trace's ``decision_id``)."""

    found = stored_trace(connection, decision_id)
    if found is None:
        return []
    decision = str(found.get("decision_id") or decision_id)
    body: Mapping[str, Any] = found.get("trace") or {}
    chosen = found.get("chosen_ref")
    manifest = {"detail_table": packets.ROUTER_DECISIONS, "detail_id": decision,
                "packet_record_id": _packet(connection, decision)}
    cutoff = Cutoff.current()
    out: list[dict[str, Any]] = []
    for ref, row in sorted((body.get("candidates") or {}).items()):
        forecast = ((row or {}).get("sensors") or {}).get("llm_forecast")
        main_lo = (row or {}).get("main_lo")
        if not isinstance(forecast, Mapping) or not main_lo:
            continue
        for lag in rq.POLICY_LAGS:
            p = forecast.get(f"p_cold_{lag}")
            if not isinstance(p, (int, float)) or isinstance(p, bool):
                continue
            target = PredictionTarget(
                kind=KIND, members=(TargetMember(MEMBER_LEARNING_OBJECT, str(main_lo)),), unit="binary",
                event_version=f"{forecast.get('schema') or rq.LLM_POLICY_SCHEMA}:p_cold_{lag}",
                resolver_version=RESOLVER, action_kind="plan_option", action_id=str(ref),
                horizon_kind="days_after_block", horizon=str(lag), anchor_kind="router_decision",
                anchor_id=decision)
            out.append({
                "option": str(ref), "lag_days": lag, "scored": ref == chosen,
                "forecast": {"p": float(p), "distribution": binary_distribution(float(p), event=EVENT)},
                "snapshot": {
                    "schema": SNAPSHOT_SCHEMA,
                    "cutoff": {"cutoff": cutoff.to_dict(), "absent": None,
                               "source": {"router_objective_trace": found.get("id"), "decision_id": decision,
                                          "trace_created_at": found.get("created_at")}},
                    "target": {"target": target.to_dict(), "target_hash": target.target_hash(),
                               "stated_by": "router_trace", "unversioned": ["resolver_version"]},
                    "provenance": {"forecaster": "router_llm", "schema": forecast.get("schema"),
                                   "model": forecast.get("model"),
                                   "reached_qbar": bool(forecast.get("reached_qbar"))},
                    "manifest": manifest,
                },
            })
    return out


__all__ = ["EVENT", "KIND", "RESOLVER", "option_forecasts"]
