"""Modelling-paper observation 8, outside-assessment D1 and plan-review C7: AD's monitoring sequences.

Observation 8: the confidence sequence used to tune the normal mixture's ρ from the realized half-ranges, so its
time-uniform coverage failed when the ranges drifted (5.875% of 20,000 adverse null runs against α = 5%, with the
same rule at a fixed ρ at 3.165%). D1: the dose report set each row's range by the arm drawn for it (not predictable;
40% of seeded null runs excluded 0 under monitoring). C7: ``label`` read a flat curve as positive. Since amendment A18
(``docs/reviews/adaptive-difficulty-ad23.md``) ``monitoring.confidence_sequence`` is the predictable plug-in betting
sequence and the dose report passes the predictable range. Its sequence is a running intersection, so whether 0 was
ever excluded up to row n is read at row n: one call per run covers continuous monitoring. Triage:
``docs/reviews/modelling-paper-findings-triage.md`` (8, D1, C7, "Landing 3 (monitoring)").
"""

from __future__ import annotations

import numpy as np
import pytest

from learnloop.adaptive_difficulty import monitoring as MON
from learnloop.adaptive_difficulty.dose_report import TESTED, OfferOutcome, label, offer_effect

ADVERSE_RUNS = 2_000
ADVERSE_STEPS = 2_000
QUIET = 500        # increments with half-range 0.01 before the contested ones (half-range 1)


@pytest.mark.arc_close
def test_08_the_sequence_covers_a_zero_mean_at_every_time_in_at_least_95_percent_of_null_runs():
    """Amendment A18's validity figure: the adverse shape (near-certain forecasts, then contested ones; increments
    Rademacher times their half-range, the extreme case for a bounded range; mean exactly 0), seeded. The betting
    sequence misses a zero mean at some time in 4.2% of 2,000 runs; before the amendment the data-tuned normal mixture
    missed in 5.875% of 20,000 (this test as a strict xfail on the old code)."""

    rng = np.random.default_rng(2026)
    half = np.r_[np.full(QUIET, 0.01), np.ones(ADVERSE_STEPS - QUIET)]
    ranges = np.c_[-half, half]
    misses = 0
    for _ in range(ADVERSE_RUNS):
        sequence = MON.confidence_sequence(half * rng.choice((-1.0, 1.0), size=ADVERSE_STEPS), ranges=ranges)
        misses += sequence["lower"] > 0 or sequence["upper"] < 0
    assert misses / ADVERSE_RUNS == pytest.approx(0.042, abs=1e-9)
    assert misses / ADVERSE_RUNS <= MON.ALPHA


def test_08_the_sequence_narrows_and_names_its_method():
    wide = MON.confidence_sequence([0.1] * 20, ranges=[(-1, 1)] * 20)
    narrow = MON.confidence_sequence(list(np.random.default_rng(3).choice((-0.9, 1.1), size=2000)),
                                     ranges=[(-0.9, 1.1)] * 2000)
    assert narrow["half_width"] < wide["half_width"]
    assert narrow["lower"] <= narrow["mean"] <= narrow["upper"]
    assert wide["method"] == narrow["method"] == MON.SEQUENCE_VERSION


def test_08_zero_is_decided_exactly():
    """0 is always one of the candidate means, so a sequence that keeps 0 reports an interval containing it."""

    sequence = MON.confidence_sequence([0.3, -0.2, 0.1, 0.0, -0.1], ranges=[(-1.0, 2.0)] * 5)
    assert sequence["lower"] <= 0.0 <= sequence["upper"]


# -- D1: the dose report's randomized-offer sequence ---------------------------------------------------------------

#: The default reading-dose propensities: ``dose_floor`` 0.1 per variant, the rest on ``none``.
_PROPENSITIES = {"none": 0.8, "extra_worked_example": 0.1, "extra_question": 0.1}


def _share_excluding_zero(runs: int, rows_per_run: int, seed: int, *, effect: float = 0.0,
                          success: float = 0.6) -> float:
    """Runs where ``offer_effect``'s sequence for the worked example excluded 0 by the last row (a running
    intersection, so this is "at any time"): the variant's cold outcome Bernoulli(``success + effect``), every other
    arm's Bernoulli(``success``)."""

    arms = list(_PROPENSITIES)
    rng = np.random.default_rng(seed)
    hits = 0
    for _ in range(runs):
        draws = rng.choice(len(arms), size=rows_per_run, p=[_PROPENSITIES[a] for a in arms])
        chance = np.where(draws == 1, success + effect, success)
        outcomes = rng.random(rows_per_run) < chance
        rows = [OfferOutcome(arms[d], _PROPENSITIES, float(y)) for d, y in zip(draws, outcomes, strict=True)]
        sequence = offer_effect(rows, "extra_worked_example")["sequence"]
        hits += bool(sequence) and (sequence["lower"] > 0 or sequence["upper"] < 0)
    return hits / runs


def test_d1_the_ranges_the_report_passed_understated_the_predictable_range():
    """Each row's range was set by the arm drawn for that row; the range known before the row is
    ``[−1/p_none, 1/p_v]``. At the default propensities the expected squared half-range was 11.25 times too small."""

    predictable = ((1 / 0.1 + 1 / 0.8) / 2) ** 2
    as_passed = 0.1 * (1 / 0.1 / 2) ** 2 + 0.8 * (1 / 0.8 / 2) ** 2 + 0.1 * 0.0
    assert predictable / as_passed == pytest.approx(11.25)


def test_d1_every_row_gets_the_predictable_range():
    rows = [OfferOutcome("extra_worked_example", _PROPENSITIES, 1.0), OfferOutcome("none", _PROPENSITIES, 0.0),
            OfferOutcome("extra_question", _PROPENSITIES, 1.0)]
    expected = MON.confidence_sequence([10.0, -0.0, 0.0], ranges=[(-1.25, 10.0)] * 3)
    assert offer_effect(rows, "extra_worked_example")["sequence"] == expected


def test_d1_the_randomized_offer_sequence_covers_a_zero_effect_under_continuous_monitoring():
    """Before amendment A18 the sequence excluded 0 in 40% of these null runs (this test as a strict xfail); now in
    1.3% (4 of 300)."""

    assert _share_excluding_zero(300, 200, 2026) <= MON.ALPHA


def test_d1_a_real_effect_can_be_shown():
    """The predictable range under the old normal mixture could not exclude 0 at 200 rows even for the largest effect
    (half-width 1.207, so in no run); the betting sequence shows a 0.3 effect in 10% of seeded runs by 200 rows and
    40% by 1,000 (the figures amendment A18 records)."""

    assert _share_excluding_zero(100, 200, 7, effect=0.3) == pytest.approx(0.10)
    assert _share_excluding_zero(100, 1000, 7, effect=0.3) == pytest.approx(0.40)


def test_d1_rows_enter_in_the_order_their_outcomes_became_known():
    late_first = [OfferOutcome("extra_worked_example", _PROPENSITIES, 1.0, matured_at="2026-05-20T00:00:00Z"),
                  OfferOutcome("none", _PROPENSITIES, 1.0, matured_at="2026-05-18T00:00:00Z")]
    in_order = list(reversed(late_first))
    assert offer_effect(late_first, "extra_worked_example")["sequence"] == \
        offer_effect(in_order, "extra_worked_example")["sequence"]


def test_c7_a_flat_curve_never_agrees_in_sign():
    """C7 (MP-35): ``math.copysign(1.0, 0.0)`` is +1, so a flat curve used to agree with a positive sequence."""

    assert label(0.0, {"sequence": {"n": 10, "lower": 0.1, "upper": 0.5}}) != TESTED
    assert label(0.2, {"sequence": {"n": 10, "lower": 0.1, "upper": 0.5}}) == TESTED
