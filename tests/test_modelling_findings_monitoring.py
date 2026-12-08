"""Modelling-paper observation 8, outside-assessment D1 and plan-review C7: AD's monitoring sequences (amendment A19 of
``docs/reviews/adaptive-difficulty-ad23.md``; triage ``docs/reviews/modelling-paper-findings-triage.md``, 8, D1, C7 and
"Landing 3 (monitoring)").

Observation 8: the confidence sequence tuned the normal mixture's ρ from the realized half-ranges, so its time-uniform
coverage failed when the ranges drifted (5.875% of 20,000 adverse null runs against α = 5%). Since A19 ρ lies on a
fixed grid (``monitoring.RHO_GRID``), a mixture of supermartingales for the running average of the conditional means,
read on the completed prefix of the stream. D1: the dose report's "tested by randomized offers" sequence set each row's
range by the arm drawn (40% of null runs excluded 0); A19 retired the label, which also removes C7's code path:
``tests/test_ad3_dose_arm.py::test_no_line_is_labelled_tested_by_randomized_offers``. The tests here read the
intervals ``confidence_sequence`` returns along whole monitored paths, against an independent high-precision
inversion (``decimal``), and the callers' prefix cut.
"""

from __future__ import annotations

import math
from decimal import Decimal, localcontext

import numpy as np
import pytest

from learnloop.adaptive_difficulty import monitoring as MON

TARGET = math.log(1.0 / MON.ALPHA)
ADVERSE_RUNS = 2_000
ADVERSE_STEPS = 2_000
QUIET = 500        # increments with half-range 0.01 before the contested ones (half-range 1)


def _exact_half_width(half_ranges: np.ndarray, n: int) -> Decimal:
    """``B(V_n)/n`` solved in 60-digit decimal arithmetic, independently of the code's float evaluation."""

    with localcontext() as context:
        context.prec = 60
        variance = sum((Decimal(float(h)) ** 2 for h in half_ranges), Decimal(0))
        goal = Decimal(1) / Decimal(str(MON.ALPHA))
        grid = [Decimal(1) / Decimal(1000) * Decimal(4) ** k for k in range(12)]

        def capital(b: Decimal) -> Decimal:
            return sum(((rho / (variance + rho)).sqrt() * (b * b / (2 * (variance + rho))).exp() for rho in grid),
                       Decimal(0)) / len(grid)

        low, high = Decimal(0), Decimal(1)
        while capital(high) < goal:
            high *= 2
        for _ in range(120):
            middle = (low + high) / 2
            if capital(middle) < goal:
                low = middle
            else:
                high = middle
        return high / n


def _exact_mean(values: np.ndarray) -> Decimal:
    with localcontext() as context:
        context.prec = 60
        return sum((Decimal(float(v)) for v in values), Decimal(0)) / len(values)


def _misses_at_some_step(increments: np.ndarray, half: np.ndarray, means: np.ndarray | None = None) -> np.ndarray:
    """Per run (the last axis is time), whether the mixture ever rejects the running average of the conditional means
    (``means``, default 0) at some step: ``log M(S_n − Σ μ_i, V_n) ≥ log(1/α)``. Fast; tied to the returned intervals by
    :func:`test_08_the_returned_intervals_match_the_mixture_and_the_exact_inversion_along_whole_paths`."""

    centred = increments if means is None else increments - means
    s = np.cumsum(centred, axis=-1)
    v = np.cumsum(np.broadcast_to(half ** 2, increments.shape), axis=-1)
    return np.any(MON._log_mixture(s, v) >= TARGET, axis=-1)


def test_08_the_returned_intervals_match_the_mixture_and_the_exact_inversion_along_whole_paths():
    """At every step of 30 monitored paths (200 rows each, drifting half-ranges, a varying conditional mean): the
    returned interval covers the true running average exactly when the mixture does not reject it, and it is never
    narrower than the 60-digit inversion around the exact mean (nor more than 1e-6 wider, but where the hull clips
    it). A replacement returning the sample mean at any one step fails here."""

    rng = np.random.default_rng(13)
    for _ in range(30):
        half = np.where(np.arange(200) < 40, 0.05, rng.uniform(0.2, 2.0, 200))
        mu = half * rng.uniform(-0.6, 0.6, 200)               # each row's conditional mean, inside its range
        values = np.where(rng.random(200) < (1 + mu / half) / 2, half, -half)  # Bernoulli on the range's ends
        for n in range(1, 201):
            sequence = MON.confidence_sequence(values[:n], ranges=np.c_[-half[:n], half[:n]])
            running = float(np.mean(mu[:n]))
            covered = sequence["lower"] <= running <= sequence["upper"]
            rejected = MON._log_mixture(math.fsum(values[:n] - mu[:n]), float(np.sum(half[:n] ** 2))) >= TARGET
            assert covered or rejected, (n, sequence, running)
            if n in (1, 2, 3, 50, 120, 200):
                exact = _exact_half_width(half[:n], n)
                centre = _exact_mean(values[:n])
                hull = float(np.mean(half[:n]))
                assert Decimal(sequence["lower"]) <= max(centre - exact, Decimal(-hull) + Decimal("1e-15"))
                assert Decimal(sequence["upper"]) >= min(centre + exact, Decimal(hull) - Decimal("1e-15"))
                assert sequence["upper"] - sequence["lower"] <= float(2 * exact) * (1 + 1e-6) + 1e-12


def test_08_the_sequence_covers_the_running_average_at_every_step_in_at_least_95_percent_of_adverse_null_runs():
    """A19's validity figure on the adverse shape (near-certain forecasts, then contested ones; increments Rademacher
    times their half-range, the extreme case for a bounded range; mean exactly 0), watched at every step: 1.4% of
    2,000 runs miss. Before A19 the data-tuned mixture missed in 5.875% of 20,000 (5.5% of these 2,000). The returned
    intervals of the first 20 runs are read at every step too."""

    rng = np.random.default_rng(2026)
    half = np.r_[np.full(QUIET, 0.01), np.ones(ADVERSE_STEPS - QUIET)]
    misses = 0
    for run in range(ADVERSE_RUNS):
        increments = half * rng.choice((-1.0, 1.0), size=ADVERSE_STEPS)
        missed = bool(_misses_at_some_step(increments, half))
        misses += missed
        if run < 20:
            returned = any(not (s["lower"] <= 0.0 <= s["upper"]) for s in
                           (MON.confidence_sequence(increments[:n], ranges=np.c_[-half[:n], half[:n]])
                            for n in range(QUIET, ADVERSE_STEPS + 1, 50)))
            assert returned <= missed
    assert misses / ADVERSE_RUNS == pytest.approx(0.014, abs=1e-9)
    assert misses / ADVERSE_RUNS <= MON.ALPHA


def test_08_the_reviews_counterexamples_are_covered():
    """The review of the withdrawn A18 (its items 1 to 3): constant increments of 0.1 (conditional mean 0.1), and
    +1 then −1 runs whose running average of conditional means is 0, each in a range [−1, 1], read at every step. The
    betting sequence returned the singleton 0.0998 for the first, [0, 0] (a fabricated fallback) for the second and
    [0.061, 0.847] for the third; the mixture covers each running average at every step."""

    cases = [[0.1] * 400, [1.0] * 100 + [-1.0] * 100, [1.0] * 10 + [-1.0] * 10, [1.0, -1.0] * 6 + [1.0]]
    for values in cases:
        for n in range(1, len(values) + 1):
            sequence = MON.confidence_sequence(values[:n], ranges=[(-1.0, 1.0)] * n)
            truth = float(np.mean(values[:n]))  # deterministic rows: each conditional mean is the row
            assert sequence["lower"] <= truth <= sequence["upper"], (n, truth, sequence)
            assert sequence["lower"] < sequence["upper"]


def test_08_invalid_rows_are_refused_not_clipped():
    """The review's item 6: an observation outside its declared range gave the betting sequence NaNs and a confident
    singleton. Such rows, and non-finite values or bounds, are refused."""

    for values, ranges in (([10.0], [(0.0, 1.0)]), ([0.5, float("nan")], [(0.0, 1.0)] * 2),
                           ([0.5], [(0.0, float("inf"))]), ([float("inf")], None), ([6.0], None)):
        with pytest.raises(ValueError):
            MON.confidence_sequence(values, ranges=ranges)
    assert MON.confidence_sequence([MON.LOG_LOSS_BOUND, -MON.LOG_LOSS_BOUND])["n"] == 2  # the bound itself is in range


def test_08_cancellation_and_overflow_fail_closed():
    """The review's numerical cases: exact deterministic rows whose float mean cancels ([1e16, 1, −1e16] with
    degenerate ranges, running average 1/3), and a range of ±1e154 where squares overflow (the exact half-width is
    about 2.67e155, clipped by the hull ±1e154). The interval holds the truth; nothing reads NaN as a rejection; a
    scale beyond the grid's reach returns the hull, marked uncertified, never a narrow interval."""

    exact = MON.confidence_sequence([1e16, 1.0, -1e16], ranges=[(1e16, 1e16), (1.0, 1.0), (-1e16, -1e16)])
    assert exact["lower"] <= 1 / 3 <= exact["upper"] and exact["certified"]
    huge = MON.confidence_sequence([0.0], ranges=[(-1e154, 1e154)])
    assert huge["lower"] <= -1e154 and huge["upper"] >= 1e154
    assert float(_exact_half_width(np.array([1e154]), 1)) > 1e154  # the hull, not the mixture, binds here
    for scale in (1e200, 1e300):
        far = MON.confidence_sequence([0.0, scale / 2], ranges=[(-scale, scale)] * 2)
        assert far["lower"] <= -scale / 2 and far["upper"] >= scale / 2 + 0.0
        assert math.isfinite(far["lower"]) and math.isfinite(far["upper"])
    tiny = MON.confidence_sequence([1e-300, -1e-300], ranges=[(-1e-300, 1e-300)] * 2)
    assert tiny["lower"] <= 0.0 <= tiny["upper"]


def test_08_continuous_monitoring_covers_each_flags_running_average_under_twin_forecasts():
    """Not a gate: G-AD3-9's null (two forecasters, each the truth's logit plus independent N(0, 0.3²) noise, on
    p ~ U(0.3, 0.9)), each of the five comparison flags on its own independent draws, read at every one of 300 steps.
    The target is each run's running average of the conditional log-loss differences, known here from the true p:
    the mixture must cover it at every step at once in at least 95% of 2,000 runs per flag (measured 0.05% to 0.3%; any
    of the five 0.75%: the flags are not adjusted for multiplicity, A19). The returned intervals of 10 runs per flag
    are read at every step and agree with the mixture."""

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
        missed = _misses_at_some_step(values, half, means)
        per_flag.append(missed)
        lows, highs = np.minimum(at_one, at_zero), np.maximum(at_one, at_zero)
        for run in range(10):
            returned = False
            for n in range(1, steps + 1):
                s = MON.confidence_sequence(values[run, :n], ranges=np.c_[lows[run, :n], highs[run, :n]])
                returned |= not (s["lower"] <= float(np.mean(means[run, :n])) <= s["upper"])
            assert returned <= bool(missed[run])
    rates = [float(m.mean()) for m in per_flag]
    assert max(rates) <= MON.ALPHA, rates
    assert float(np.mean(np.any(np.stack(per_flag), axis=0))) == pytest.approx(0.0075, abs=1e-9)


# -- the callers' completed prefix ----------------------------------------------------------------------------------


def _record(n: int, y: float):
    from learnloop.adaptive_difficulty import arms as A

    created = f"2026-10-12T{n // 3600:02d}:{n // 60 % 60:02d}:{n % 60:02d}Z"
    return A.Record(attempt_id=f"att{n:05d}", learning_object_id="lo", cell=("f", "retrieval"), capability="retrieval",
                    y=y, category=2 if y else 0, warmth=0.0, first_attempt_lo=True, first_surface_cell=True,
                    after_reading=False, after_verdict=False, created_at=created,
                    p={A.SUBJECT: 0.25, A.LO: 0.75, A.UNIFORM: 0.75, "mastery_ekf": 0.75})


def test_08_held_failures_cannot_make_resolved_successes_look_like_harm():
    """The review's blocker: forecasts 0.25 (the live model) against 0.75, outcomes fair coins, so every conditional
    loss difference has mean 0; the failures' grades are held while the successes resolve. Reading the resolved rows
    alone gave [0.72, 1.48] at 100 successes, a false "worse"; the stream is cut before the first held row, so no
    flag fires and the field-rule sequences read only the prefix."""

    from learnloop.adaptive_difficulty import report as R

    rng = np.random.default_rng(5)
    outcomes = (rng.random(200) < 0.5).astype(float)
    records = [_record(n, y) for n, y in enumerate(outcomes) if y == 1.0]       # the successes, resolved
    held = [(_record(n, y).created_at, _record(n, y).attempt_id) for n, y in enumerate(outcomes) if y == 0.0]
    flags, lines = R._flags_and_lines(records, [], selected_outcomes=[], delivered=[], lowerings=[],
                                      now="2026-10-13T00:00:00Z", unresolved=held)
    sharing = next(f for f in flags if f["flag"] == "sharing_worse_than_topic_only")
    first_held = min(held)
    kept = [r for r in records if (r.created_at, r.attempt_id) < first_held]
    assert sharing["prefix"] == {"cut_before": first_held[1], "withheld": len(records) - len(kept)}
    assert sharing["detail"]["n"] == len(kept) and not sharing["fires"]
    rule = R._field_rule(records, R.A.SUBJECT, R.A.LO, held)
    assert rule["first_attempt_lo"]["sequence"]["n"] == len(kept)
    assert rule["first_attempt_lo"]["improvement"]["n"] == len(records)  # the bootstrap still reads every row
    diffs, ranges = MON.difference_terms([r.__dict__ for r in records], R.A.SUBJECT, R.A.LO)
    uncut = MON.confidence_sequence(diffs, ranges=ranges)
    assert uncut["lower"] > 0  # what reading the resolved rows alone would have said


def test_08_a_held_grade_in_a_seeded_vault_cuts_the_prefix(tmp_path, monkeypatch):
    """Through the replay and the prequential harness on a seeded vault: with no grade pending every scored record
    enters; with the second attempt's grade held for review, the stream stops before it."""

    from learnloop import held_grades
    from learnloop.adaptive_difficulty import arms as A
    from learnloop.daily_plan.engine import build_plan
    from learnloop.db.connection import connect
    from learnloop.db.repositories import Repository
    from learnloop.vault.loader import load_vault

    from tests.ad23_fakes import env_for
    from tests.ad3_subject_view_helpers import MINE, OTHER, _serve_and_answer, _two_los

    paths = _two_los(tmp_path)
    env, clock = env_for(paths, items=OTHER + MINE)
    build_plan(env, kind="normal", budget=20.0, remembered=20, minutes_source="chip")
    assert len(_serve_and_answer(paths, env, clock, correct=True, steps=5)) == 5

    def prequential() -> dict:
        from contextlib import closing

        with closing(connect(paths.sqlite_path, read_only=True)) as connection:
            return A.prequential(load_vault(paths.root), Repository(paths.sqlite_path), connection, arms=(A.SUBJECT,))

    free = prequential()
    assert free["unresolved"] == [] and MON.completed_prefix(free["records"], free["unresolved"])[1]["withheld"] == 0
    second = free["records"][1].attempt_id
    real = held_grades.held_for_review_attempts
    monkeypatch.setattr(held_grades, "held_for_review_attempts",
                        lambda connection, ids: frozenset({second}) | real(connection, ids))
    from learnloop.adaptive_difficulty import replay as RP

    RP.clear_cache()
    held = prequential()
    kept, cut = MON.completed_prefix(held["records"], held["unresolved"])
    assert cut["cut_before"] == second and [r.attempt_id for r in kept] == [free["records"][0].attempt_id]
    assert cut["withheld"] == len(held["records"]) - 1
    assert (len(free["records"]), len(held["records"]), cut["withheld"]) == (5, 4, 3)  # the cut's cost, A19


def test_08_completed_prefix_cuts_before_any_split_filters():
    records = [_record(n, 1.0) for n in range(6)]
    kept, cut = MON.completed_prefix(records, [(records[3].created_at, records[3].attempt_id)])
    assert [r.attempt_id for r in kept] == ["att00000", "att00001", "att00002"]
    assert cut == {"cut_before": "att00003", "withheld": 3}
    assert MON.completed_prefix(records, [])[1] == {"cut_before": None, "withheld": 0}


def test_08_the_forecast_audits_paired_interval_is_descriptive():
    """The forecast audit reads resolved presentations only, and a strict prefix would freeze it at the first one
    never answered: its interval is presented as descriptive and complete-case, with no anytime-valid claim, and
    rounded outward."""

    from learnloop.adaptive_difficulty import scoring

    left = {f"pp{k:03d}": (0.7, float(k % 3 != 0)) for k in range(60)}
    right = {f"pp{k:03d}": (0.5, float(k % 3 != 0)) for k in range(60)}
    paired = scoring._paired(left, right)
    assert paired["interval_kind"] == scoring.PAIRED_INTERVAL_KIND
    assert "descriptive" in paired["interval_kind"] and "not anytime-valid" in paired["interval_kind"]
    terms = [MON.log_loss_difference(left[k][0], right[k][0], left[k][1]) for k in sorted(left)]
    sequence = MON.confidence_sequence([t[0] for t in terms], ranges=[t[1] for t in terms])
    assert paired["interval"][0] <= sequence["lower"] and paired["interval"][1] >= sequence["upper"]
