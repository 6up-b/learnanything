"""Modelling-paper observation 20: the prefetch opening model gives a source it has not seen no ``beta_src`` term.

``figures.prefetch_model`` states ``beta_src[s] ~ N(0, sigma^2)`` for every source, ``sigma`` on the pooling grid.
``OpenPosterior.features`` adds a source's coordinate only for sources in the filtered history, so a Thompson draw
for a new source treats its offset as exactly 0. Triage: ``docs/reviews/modelling-paper-findings-triage.md``
section 20.
"""

from __future__ import annotations

import numpy as np
import pytest

from learnloop.figures import prefetch_model as PM


def _logit_variance(posterior: PM.OpenPosterior, h: np.ndarray) -> float:
    """The predictive variance of ``h . theta`` under the grid mixture the draws sample from."""

    mean = sum(w * float(h @ m) for w, m in zip(posterior.weights, posterior.means, strict=True))
    second = sum(w * (float(h @ c @ h) + float(h @ m) ** 2)
                 for w, m, c in zip(posterior.weights, posterior.means, posterior.covs, strict=True))
    return second - mean * mean


@pytest.mark.xfail(strict=True, reason=(
    "observation 20: an unseen source's opening logit has the same predictive variance as a candidate with no "
    "source (1.914 after two decisions from source a); its beta_src prior should add E[sigma^2] = 1.382"))
def test_20_an_unseen_sources_offset_is_drawn_from_its_prior():
    posterior = PM.open_posterior([PM.Observation("plan", "a", 0.5, True), PM.Observation("plan", "a", 0.5, False)])
    unseen = _logit_variance(posterior, posterior.features("plan", "b", 0.5))
    no_source = _logit_variance(posterior, posterior.features("plan", None, 0.5))
    sigma2 = sum(w * sigma ** 2 for w, (_tau, sigma) in zip(posterior.weights, posterior.grid, strict=True))
    assert unseen == pytest.approx(no_source + sigma2, abs=1e-9)


def _model(blocked_minutes: float) -> PM.Model:
    """A prefetch model whose candidate's EU sits near 0: an opening posterior from 33 built decisions (3 opened), a
    one-minute wait and a measured pause cost of ``blocked_minutes`` scaled by a pause probability near one half."""

    history = ([PM.Observation("plan", "a", 0.2, False) for _ in range(30)]
               + [PM.Observation("plan", "a", 0.2, True) for _ in range(3)])
    return PM.Model(
        opening=PM.open_posterior(history),
        pause=PM.PausePosterior(mean=np.zeros(2), cov=np.eye(2) * 0.01, load_mean=0.0, load_sd=1.0, days=10,
                                pauses=1),
        waits=PM.Waits(minutes={"grammar": 1.0}, counts={"grammar": 5}, pressed_mix={"grammar": 1.0}),
        blocked_minutes=blocked_minutes, load_today=0.0)


@pytest.mark.xfail(strict=True, reason=(
    "D6: Model.decide builds on one Thompson draw that is not among the 64 whose share is logged, so a built decision "
    "logs propensity 0.0 (seed 34: 5 of 3,000 seeds, 2.3% of the 215 builds) and an unbuilt one 1.0 (seed 14 at a "
    "low cost); an IPS reader would weigh such a row by 1/0"))
def test_d6_a_decision_logs_a_propensity_its_own_action_could_have():
    candidate = PM.Candidate("plan", "a", 0.2)
    built = _model(0.7).decide(candidate, np.random.default_rng(34))
    not_built = _model(0.05).decide(candidate, np.random.default_rng(14))
    assert (built.build, not_built.build) == (True, False)
    assert built.propensity > 0.0 and not_built.propensity < 1.0, (built.propensity, not_built.propensity)
