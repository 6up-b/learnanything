"""Modelling-paper observation 8, outside-assessment D1 and plan-review C7: AD's monitoring sequences (amendment A19 of
``docs/reviews/adaptive-difficulty-ad23.md``; triage ``docs/reviews/modelling-paper-findings-triage.md``, 8, D1, C7 and
"Landing 3 (monitoring)").

Observation 8: the confidence sequence tuned the normal mixture's ρ from the realized half-ranges, so its time-uniform
coverage failed when the ranges drifted (5.875% of 20,000 adverse null runs against α = 5%). Since A19 ρ lies on a
fixed grid (``monitoring.RHO_GRID``), a mixture of supermartingales for the running average of the conditional means.
D1: the dose report's "tested by randomized offers" sequence set each row's range by the arm drawn (40% of null runs
excluded 0); A19 retired the label (no valid sequence reaches it at one learner's volume), which also removes C7's
code path (a flat curve read as positive): ``tests/test_ad3_dose_arm.py::test_no_line_is_labelled_tested_by_randomized_offers``.
The betting sequence of the withdrawn A18 failed the review's counterexamples 1, 3 and 6, kept here.
"""

from __future__ import annotations

import math

import numpy as np
import pytest

from learnloop.adaptive_difficulty import monitoring as MON

TARGET = math.log(1.0 / MON.ALPHA)
ADVERSE_RUNS = 2_000
ADVERSE_STEPS = 2_000
QUIET = 500        # increments with half-range 0.01 before the contested ones (half-range 1)


def _misses_at_some_step(increments: np.ndarray, half: np.ndarray, means: np.ndarray | None = None) -> np.ndarray:
    """Per run (the last axis is time), whether the sequence ever excludes the running average of the conditional
    means (``means``, default 0): ``|S_n − Σ μ_i| ≥ B(V_n)`` at some ``n``, read on the mixture's log capital."""

    centred = increments if means is None else increments - means
    s = np.cumsum(centred, axis=-1)
    v = np.cumsum(np.broadcast_to(half ** 2, increments.shape), axis=-1)
    return np.any(MON._log_mixture(s, v) >= TARGET, axis=-1)


def test_08_the_sequence_covers_the_running_average_at_every_step_in_at_least_95_percent_of_adverse_null_runs():
    """A19's validity figure on the adverse shape (near-certain forecasts, then contested ones; increments Rademacher
    times their half-range, the extreme case for a bounded range; mean exactly 0), watched at every step: 1.4% of
    2,000 runs miss. Before A19 the data-tuned mixture missed in 5.875% of 20,000 (5.5% of these 2,000)."""

    rng = np.random.default_rng(2026)
    half = np.r_[np.full(QUIET, 0.01), np.ones(ADVERSE_STEPS - QUIET)]
    misses = sum(bool(_misses_at_some_step(half * rng.choice((-1.0, 1.0), size=ADVERSE_STEPS), half))
                 for _ in range(ADVERSE_RUNS))
    assert misses / ADVERSE_RUNS == pytest.approx(0.014, abs=1e-9)
    assert misses / ADVERSE_RUNS <= MON.ALPHA


def test_08_the_interval_is_the_mixtures_inversion_rounded_outward():
    """The reported endpoints lie on the rejecting side of the mixture's boundary (never inside it), and a point
    just inside either endpoint is not rejected: the bisection keeps the rejecting end and the endpoints are rounded
    outward."""

    rng = np.random.default_rng(8)
    for n in (1, 2, 7, 60, 300, 2000):
        half = rng.uniform(0.0, 3.0, n)
        values = half * rng.uniform(-1.0, 1.0, n)
        sequence = MON.confidence_sequence(values, ranges=np.c_[-half, half])
        variance = float(np.sum(half ** 2))
        for end in (sequence["lower"], sequence["upper"]):
            assert MON._log_mixture(n * (sequence["mean"] - end), variance) >= TARGET
        width = sequence["upper"] - sequence["lower"]
        for inside in (sequence["lower"] + 1e-6 * width, sequence["upper"] - 1e-6 * width):
            assert MON._log_mixture(n * (sequence["mean"] - inside), variance) < TARGET
        assert sequence["method"] == MON.SEQUENCE_VERSION


def test_08_the_reviews_counterexamples_are_covered():
    """The review of the withdrawn A18 (its items 1 to 3): constant increments of 0.1 (conditional mean 0.1), and
    +1 then −1 runs whose running average of conditional means is 0, each in a range [−1, 1]. The betting sequence
    returned the singleton 0.0998 for the first, [0, 0] (a fabricated fallback) for the second and [0.061, 0.847] for
    the third; the mixture covers each (no running intersection: the target moves with n)."""

    cases = [([0.1] * 2000, 0.1), ([1.0] * 100 + [-1.0] * 100, 0.0), ([1.0] * 10 + [-1.0] * 10, 0.0)]
    for values, truth in cases:
        sequence = MON.confidence_sequence(values, ranges=[(-1.0, 1.0)] * len(values))
        assert sequence["lower"] <= truth <= sequence["upper"], (truth, sequence)
        assert sequence["lower"] < sequence["upper"]
    first = MON.confidence_sequence([1.0] * 100, ranges=[(-1.0, 1.0)] * 100)
    assert first["lower"] <= 1.0 <= first["upper"]


def test_08_invalid_rows_are_refused_not_clipped():
    """The review's item 6: an observation outside its declared range gave the betting sequence NaNs and a confident
    singleton. Such rows, and non-finite values or bounds, are refused."""

    for values, ranges in (([10.0], [(0.0, 1.0)]), ([0.5, float("nan")], [(0.0, 1.0)] * 2),
                           ([0.5], [(0.0, float("inf"))]), ([float("inf")], None), ([6.0], None)):
        with pytest.raises(ValueError):
            MON.confidence_sequence(values, ranges=ranges)
    assert MON.confidence_sequence([MON.LOG_LOSS_BOUND, -MON.LOG_LOSS_BOUND])["n"] == 2  # the bound itself is in range


def test_08_the_interval_reads_only_the_sums_so_row_order_does_not_change_it():
    rng = np.random.default_rng(4)
    half = rng.uniform(0.1, 2.0, 50)
    values = half * rng.uniform(-1.0, 1.0, 50)
    order = rng.permutation(50)
    forward = MON.confidence_sequence(values, ranges=np.c_[-half, half])
    shuffled = MON.confidence_sequence(values[order], ranges=np.c_[-half, half][order])
    assert forward["lower"] == pytest.approx(shuffled["lower"], abs=1e-12)
    assert forward["upper"] == pytest.approx(shuffled["upper"], abs=1e-12)


def test_08_continuous_monitoring_covers_each_flags_running_average_under_twin_forecasts():
    """Not a gate: G-AD3-9's null (two forecasters, each the truth's logit plus independent N(0, 0.3²) noise, on
    p ~ U(0.3, 0.9)), each of the five comparison flags on its own independent draws, read at every one of 300 steps.
    The target is each run's running average of the conditional log-loss differences, known here from the true p:
    the sequence must cover it at every step at once in at least 95% of 2,000 runs per flag. The five flags are not
    adjusted for multiplicity (A19): the share of runs where any of the five misses is measured, not bounded."""

    runs, steps = 2_000, 300
    per_flag = []
    for flag in range(5):
        rng = np.random.default_rng(9_000 + flag)
        p = rng.uniform(0.3, 0.9, (runs, steps))
        y = (rng.random((runs, steps)) < p).astype(float)
        logit = np.log(p / (1 - p))
        a = np.clip(1.0 / (1.0 + np.exp(-(logit + rng.normal(0.0, 0.3, (runs, steps))))), *MON.CLIP)
        b = np.clip(1.0 / (1.0 + np.exp(-(logit + rng.normal(0.0, 0.3, (runs, steps))))), *MON.CLIP)
        at_one = np.log(b) - np.log(a)              # loss(a) − loss(b) when y = 1
        at_zero = np.log(1 - b) - np.log(1 - a)     # when y = 0
        values = np.where(y == 1.0, at_one, at_zero)
        means = p * at_one + (1 - p) * at_zero
        half = np.abs(at_one - at_zero) / 2.0
        per_flag.append(_misses_at_some_step(values, half, means))
    rates = [float(m.mean()) for m in per_flag]
    assert max(rates) <= MON.ALPHA, rates
    any_flag = float(np.mean(np.any(np.stack(per_flag), axis=0)))
    assert any_flag >= max(rates)
