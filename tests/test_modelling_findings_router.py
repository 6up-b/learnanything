"""Modelling-paper observations 10 and 11: the router objective's runaway guard and its two stop-acceptance counts.
Triage: ``docs/reviews/modelling-paper-findings-triage.md`` sections 10 and 11.
"""

from __future__ import annotations

from contextlib import closing

import pytest

from learnloop.daily_plan.objective_inputs import _stop_accept
from learnloop.db.connection import connect
from learnloop.db.stores import router_objective as store
from learnloop.router_objective import sessions
from learnloop.router_objective.stop_coin import _decision_stop_responses
from learnloop.router_objective.trace import explain

from tests.helpers import create_basic_vault


def _guard_crossed_row(*, stop_in_support: bool) -> dict:
    return {"trace": {
        "mixing": {"chosen": "followup:1", "drawn_component": "numeric", "propensity": 1.0},
        "session": {"minutes": 95.0, "remembered_minutes": 30.0, "guard_minutes": 90.0, "guard_crossed": True},
        "stop_in_support": stop_in_support,
    }}


def test_10_the_guard_line_claims_a_stop_offer_only_when_the_support_held_one():
    """Observation 10: before the fix the line read "This session ran long, so stopping was offered among the options;
    you can keep going." whenever the guard was crossed, also in an IH2 follow-up contest (no stop in the support)."""

    contest = explain(_guard_crossed_row(stop_in_support=False))
    assert not [line for line in contest if "stopping was offered" in line], contest
    offered = explain(_guard_crossed_row(stop_in_support=True))
    assert "This session ran long, so stopping was offered among the options; you can keep going." in offered


def _receipt(connection, *, session_id, kind, reason, decision, at):
    assert store.insert_session_receipt(connection, {
        "id": f"sr_{session_id}_{kind}_{at}", "session_id": session_id, "kind": kind, "end_reason": reason,
        "end_basis": sessions.EXPLICIT, "stop_decision_id": decision, "detail_json": "{}",
        "receipt_version": sessions.RECEIPT_VERSION, "created_at": at,
    })


@pytest.mark.xfail(strict=True, reason=(
    "observation 11: objective_inputs._stop_accept counts raw rows (acceptances only from end rows, every override "
    "row) and reads (accepted 0, overridden 2) where stop_coin's per-decision responses read (1, 1) for one stop a "
    "device's Done for today took and one stop overridden twice"))
def test_11_the_stop_acceptance_beta_counts_what_the_kappa_likelihood_counts(tmp_path):
    paths = create_basic_vault(tmp_path / "vault")
    with closing(connect(paths.sqlite_path)) as connection:
        # Stop D1: a device's Done for today took it (mobile v2's acceptance); the session then ended by closing.
        _receipt(connection, session_id="s1", kind=sessions.STOP_RESPONSE, reason=sessions.OFFERED_STOP_ACCEPTED,
                 decision="d1", at="2026-05-16T12:00:00Z")
        _receipt(connection, session_id="s1", kind=sessions.END, reason=sessions.APP_CLOSED, decision="d1",
                 at="2026-05-16T12:05:00Z")
        # Stop D2: Keep going pressed twice while it stood.
        _receipt(connection, session_id="s2", kind=sessions.STOP_RESPONSE, reason=sessions.OFFERED_STOP_OVERRIDDEN,
                 decision="d2", at="2026-05-16T13:00:00Z")
        _receipt(connection, session_id="s3", kind=sessions.STOP_RESPONSE, reason=sessions.OFFERED_STOP_OVERRIDDEN,
                 decision="d2", at="2026-05-16T13:10:00Z")
        connection.commit()
        _beta, counts = _stop_accept(connection, (1.0, 1.0))
        responses = _decision_stop_responses(connection)
    per_decision = {"accepted": sum(1 for value in responses.values() if value == "accepted"),
                    "overridden": sum(1 for value in responses.values() if value == "overridden")}
    assert counts == per_decision
