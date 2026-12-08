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
