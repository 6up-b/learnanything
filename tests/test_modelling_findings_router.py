"""Modelling-paper observations 10 and 11: the router objective's runaway guard and its two stop-acceptance counts.
Triage: ``docs/reviews/modelling-paper-findings-triage.md`` sections 10 and 11.
"""

from __future__ import annotations

import math
from contextlib import closing
from datetime import UTC, datetime, timedelta
from statistics import NormalDist

import numpy as np
import pytest

from learnloop.daily_plan.objective_inputs import _stop_accept
from learnloop.db.connection import connect
from learnloop.db.stores import router_objective as store
from learnloop.router_objective import sessions
from learnloop.router_objective.stop_coin import _decision_stop_responses
from learnloop.router_objective.trace import explain
from learnloop.router_objective.weight import Scored, Seeds, posterior, weight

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


# -- D2 (the outside assessment): the weight's posterior with two 28-day bins ------------------------------------------

_SEEDS = Seeds()
_T0 = datetime(2026, 1, 1, tzinfo=UTC)
_NEAR_BOUND = (0.11, 0.89)


def _scored(values: np.ndarray, bins: int) -> list[Scored]:
    """``values`` as closed scores spread evenly over ``bins`` consecutive 28-day bins (2 x the 14-day window)."""

    out = []
    for i, value in enumerate(values):
        decided = _T0 + timedelta(days=28 * (i * bins // len(values)) + 1 + i % 5)
        out.append(Scored(f"d{i}", decided.isoformat(), (decided + timedelta(days=15)).isoformat(), float(value)))
    return out


def _bin_totals(values: np.ndarray, bins: int) -> tuple[float, float]:
    """The mean and the CR0 cluster variance of the mean, as ``weight.posterior`` computes them."""

    index = (np.arange(len(values)) * bins) // len(values)
    mean = float(values.mean())
    totals = [float(np.sum(values[index == b] - mean)) for b in range(bins)]
    return mean, sum(t * t for t in totals) / len(values) ** 2


def _option_p(values: np.ndarray, bins: int, option: str) -> float:
    """``P(Δ > 0)`` under a candidate amendment, each a Normal update with a different variance: ``"g_factor"`` (CR1:
    the CR0 variance times G/(G−1)) or ``"floor_iid"`` (the larger of CR1 and the i.i.d. variance of the mean,
    ``s²/n``, which the variance of the mean is at least when scores in a window covary nonnegatively). As in
    ``weight.posterior``, a variance of 0 (every score equal) leaves the prior standing (``prior_zero_variance``),
    after the floor. The ``t_{G−1}`` reference the first triage recommended is not simulated here: its spike at two
    bins needs adaptive integration (the plan adjudication)."""

    mean, v = _bin_totals(values, bins)
    v *= bins / (bins - 1)
    if option == "floor_iid":
        v = max(v, float(np.var(values, ddof=1)) / len(values))
    m0, s0 = _SEEDS.m0, _SEEDS.s0
    if v <= 0:
        return NormalDist().cdf(m0 / s0)
    precision = 1 / s0 ** 2 + 1 / v
    return NormalDist().cdf((m0 / s0 ** 2 + mean / v) / precision * math.sqrt(precision))


def _near_bound_shares(bins: int, *, runs: int = 2000, n: int = 100, ratio: float = 1000.0, seed: int = 7):
    """Null runs (no effect: Gaussian scores whose mean's variance is ``ratio`` x the prior's): how often ``w``
    lands within 0.01 of a bound, under the code and under each candidate amendment."""

    rng = np.random.default_rng(seed)
    sigma = _SEEDS.s0 * math.sqrt(ratio * n)
    hits = {"code": 0, "g_factor": 0, "floor_iid": 0}
    for _ in range(runs):
        values = rng.normal(0.0, sigma, n)
        candidates = {"code": posterior(_scored(values, bins), _SEEDS).p,
                      "g_factor": _option_p(values, bins, "g_factor"),
                      "floor_iid": _option_p(values, bins, "floor_iid")}
        for name, p in candidates.items():
            w = weight(p, _SEEDS)
            hits[name] += w <= _NEAR_BOUND[0] or w >= _NEAR_BOUND[1]
    return {name: count / runs for name, count in hits.items()}


def test_d2_the_simulation_reads_the_codes_estimator():
    rng = np.random.default_rng(1)
    values = rng.normal(0.0, 0.5, 40)
    result = posterior(_scored(values, 2), _SEEDS)
    mean, v = _bin_totals(values, 2)
    precision = 1 / _SEEDS.s0 ** 2 + 1 / v
    assert (result.source, result.bins) == ("posterior", 2)
    assert result.mean == pytest.approx((_SEEDS.m0 / _SEEDS.s0 ** 2 + mean / v) / precision, rel=1e-9)


def test_d2_constant_scores_leave_the_prior_standing_under_every_candidate():
    """Every closed score equal: the code's ``prior_zero_variance`` fallback, and each candidate after its floor."""

    values = np.full(40, 0.3)
    result = posterior(_scored(values, 2), _SEEDS)
    assert result.source == "prior_zero_variance"
    for option in ("g_factor", "floor_iid"):
        assert _option_p(values, 2, option) == result.p


def test_d2_what_each_amendment_does_in_the_null_simulation():
    """Illustration for the owner question (seeded, 2,000 null runs, n = 100, the mean's variance 1,000 x the prior's):
    the share of runs that put ``w`` within 0.01 of a bound at two bins and at five."""

    two, five = _near_bound_shares(2), _near_bound_shares(5)
    assert {name: round(share, 4) for name, share in two.items()} == {"code": 0.1115, "g_factor": 0.074,
                                                                        "floor_iid": 0.0}
    assert {name: round(share, 4) for name, share in five.items()} == {"code": 0.0025, "g_factor": 0.002,
                                                                         "floor_iid": 0.0}


@pytest.mark.xfail(strict=True, reason=(
    "D2: with two 28-day bins the CR0 cluster variance has one degree of freedom and enters a Normal update as known; "
    "under no effect w lands within 0.01 of a bound in 11.15% of 2,000 seeded runs (n 100, the mean's variance "
    "1,000 x the prior's), where a calibrated rule would rarely leave the prior (spec §8.7 expects w near 0.8)"))
def test_d2_with_no_effect_two_bins_rarely_push_w_to_a_bound():
    assert _near_bound_shares(2)["code"] <= 0.05
