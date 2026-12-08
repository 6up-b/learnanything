"""Modelling-paper observation 8: ``adaptive_difficulty.monitoring.confidence_sequence`` tunes its mixing parameter
from the data.

The normal-mixture boundary ``|S_n| <= sqrt(2(V_n + rho) log(sqrt((V_n + rho)/rho)/alpha))`` holds at every n at once
with probability at least 1 - alpha only for a rho fixed in advance. The code sets
``rho_n = n0 * mean(h_i^2) / (L + log(1 + L))`` from the half-ranges seen so far, so rho moves whenever the
increments' predictable ranges drift. The simulation below (seeded, deterministic) is the most adverse ordinary
shape: a run of near-certain forecasts (tiny ranges) followed by contested ones. Increments are Rademacher times
their half-range, the extreme sub-Gaussian case the boundary is built for, with mean exactly zero, and the
sequence is watched at every n, as the AD report and its auto-flags are. Triage:
``docs/reviews/modelling-paper-findings-triage.md`` section 8.
"""

from __future__ import annotations

import math

import numpy as np
import pytest

from learnloop.adaptive_difficulty import monitoring as MON

RUNS = 20_000
STEPS = 2_000
QUIET = 500        # increments with half-range 0.01 before the contested ones (half-range 1)
SEED = 2026
_C = -2.0 * math.log(MON.ALPHA) + math.log(1.0 - 2.0 * math.log(MON.ALPHA))


def _half_ranges() -> np.ndarray:
    return np.r_[np.full(QUIET, 0.01), np.ones(STEPS - QUIET)]


def _crosses(h: np.ndarray, x: np.ndarray, rho_fixed: float | None) -> bool:
    """Whether the running sum leaves the boundary at any n: ``rho_fixed`` None is the code's data-tuned rho."""

    variance = np.cumsum(h ** 2)
    n = np.arange(1, len(h) + 1)
    rho = MON.CS_N0 * (variance / n) / _C if rho_fixed is None else np.full(len(h), rho_fixed)
    bound = np.sqrt(2.0 * (variance + rho) * np.log(np.sqrt((variance + rho) / rho) / MON.ALPHA))
    return bool(np.any(np.abs(np.cumsum(x)) > bound))


def _miss_rates() -> tuple[float, float]:
    rng = np.random.default_rng(SEED)
    h = _half_ranges()
    rho_fixed = MON.CS_N0 * float(np.mean(h ** 2)) / _C  # the same rule, tuned once on the design's mean range
    tuned = fixed = 0
    for _ in range(RUNS):
        x = h * rng.choice((-1.0, 1.0), size=STEPS)
        tuned += _crosses(h, x, None)
        fixed += _crosses(h, x, rho_fixed)
    return tuned / RUNS, fixed / RUNS


def test_08_the_vectorized_boundary_is_the_codes_boundary():
    """The simulation's boundary is ``confidence_sequence``'s half-width times n at every prefix it checks."""

    rng = np.random.default_rng(1)
    h = _half_ranges()
    x = h * rng.choice((-1.0, 1.0), size=STEPS)
    variance = np.cumsum(h ** 2)
    for n in (1, 50, QUIET, QUIET + 1, 1_000, STEPS):
        sequence = MON.confidence_sequence(x[:n], ranges=[(-r, r) for r in h[:n]])
        rho = MON.CS_N0 * (variance[n - 1] / n) / _C
        bound = math.sqrt(2.0 * (variance[n - 1] + rho) * math.log(math.sqrt((variance[n - 1] + rho) / rho) / MON.ALPHA))
        assert sequence["half_width"] * n == pytest.approx(bound, rel=1e-9)


@pytest.mark.xfail(strict=True, reason=(
    "observation 8: with rho tuned from the realized ranges the sequence misses a zero mean in 5.875% of 20,000 "
    "null runs (watched at every n), above alpha = 5%; the same rule with rho fixed in advance misses 3.165%"))
def test_08_the_sequence_covers_a_zero_mean_at_every_time_in_at_least_95_percent_of_null_runs():
    tuned, fixed = _miss_rates()
    assert fixed <= MON.ALPHA
    assert tuned <= MON.ALPHA, (tuned, fixed)
