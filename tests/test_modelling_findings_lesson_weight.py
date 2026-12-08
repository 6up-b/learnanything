"""Modelling-paper observation 1: the lesson weight's drift is held at ``p_max`` on two paths and not on a third.

``learner.lesson_weight.trajectory_success`` and ``forecast_p_a`` grow a state's logit variance by
``sigma2_drift`` per day and hold it at ``mastery.p_max``, as mastery's own ``predicted_logit_variance`` does.
``predicted_success`` grows it without the cap; it serves the first-order check likelihood, ``pool_implied_mass``,
the check-time ``p_A`` (``teacher.checks.check_mass``) and the generated-check offset (``_update_source_offset``).
Triage: ``docs/reviews/modelling-paper-findings-triage.md`` section 1.
"""

from __future__ import annotations

from types import SimpleNamespace

import pytest

from learnloop.config.schema import MasteryConfig
from learnloop.learner import lesson_weight as LW


@pytest.mark.xfail(strict=True, reason=(
    "observation 1: predicted_success does not hold the drifted variance at p_max; at mu=2, P=1, 400 days of drift "
    "(a=1, b=0) it predicts 0.76166 where the capped mastery prediction is 0.77684"))
def test_01_the_offset_likelihood_drifts_as_mastery_drifted():
    """``_update_source_offset`` scores a generated check with ``predicted_success(mu, P, drift, days)`` from the
    application's recorded prior; mastery applied that answer at ``min(P + drift*days, p_max)``."""

    config = MasteryConfig()
    state = SimpleNamespace(logit_mean=2.0, logit_variance=1.0, last_evidence_at="2025-01-01T00:00:00Z")
    at = "2026-02-05T00:00:00Z"  # 400 days later: 1.0 + 0.01 * 400 = 5.0 > p_max = 4.0
    uncapped = LW.predicted_success(2.0, 1.0, a=1.0, b=0.0, drift=config.sigma2_drift, days=400.0)
    capped = LW.trajectory_success(state, a=1.0, b=0.0, at=at, mastery_config=config)
    assert uncapped == pytest.approx(capped, abs=1e-9)


@pytest.mark.xfail(strict=True, reason=(
    "observation 1: the pool's p_A at check time (uncapped) and at resolution (forecast_p_a, capped) differ for the "
    "same state, item and horizon: 0.76893 against 0.77684 at mu=2, P=3.5, a 100-day horizon"))
def test_01_the_pools_p_a_is_the_same_number_at_check_time_and_at_resolution():
    """``check_mass`` computes the pool's ``p_A`` as ``predicted_success(mu_l, P_l, drift, days)``; the forecast it
    records is resolved by ``forecast_p_a`` from that same state at the outcome's horizon."""

    config = MasteryConfig()
    at_check = LW.predicted_success(2.0, 3.5, a=1.0, b=0.0, drift=config.sigma2_drift, days=100.0)
    forecast = {"state": {"mu": 2.0, "variance": 3.5, "last_evidence_at": "2026-01-01T00:00:00Z"}, "p_a": at_check}
    outcome = {"created_at": "2026-04-11T00:00:00Z", "item_a": 1.0, "item_b": 0.0}
    at_resolution = LW.forecast_p_a(forecast, outcome, config)
    assert at_check == pytest.approx(at_resolution, abs=1e-9)
