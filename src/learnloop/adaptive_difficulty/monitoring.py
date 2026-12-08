"""Monitoring, never gating (spec_adaptive_difficulty_v1 §10.4, D3): scores, sequences, honest lines, auto-flags.

Pure functions over prequential logs (one record per scored attempt, each arm's
probability of the §5.3 event fixed before the attempt's update). Every
constant is pre-registered in ``docs/reviews/adaptive-difficulty-ad23.md``
§1.4. Nothing here changes a switch, the config or anything served: an
auto-flag *recommends* a switch to the owner, who flips it (§10.4).
"""

from __future__ import annotations

import math
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from typing import Any

import numpy as np

CLIP = (0.005, 0.995)
LOG_LOSS_BOUND = math.log(1.0 / CLIP[0])  # ≈ 5.30
ALPHA = 0.05
#: The confidence sequence's method and its pre-registered parameters (amendment A18; :func:`confidence_sequence`).
SEQUENCE_VERSION = "prpl_hedged_capital_v1"
HEDGE_THETA = 0.5   # the published method's hedge between the two capital processes
BET_CAP = 0.5       # the published method's truncation: half of each bet's positivity limit
#: ``keep`` (numerical): the candidate means the reported endpoints are read on (0 is always added exactly).
MEAN_GRID_POINTS = 512
BOOTSTRAP_SAMPLES = 2000
BOOTSTRAP_SEED = "ad-report-v1"
BAND_REGION_BINS = ((0.6, 0.7), (0.7, 0.8), (0.8, 0.9))
READINESS_ERROR_LIMIT = 0.05
BAND_MISSED = (0.60, 0.88)
BAND_MISSED_AFTER = 200
DOSE_DISMISS_WINDOW = 30
DOSE_DISMISS_SHARE = 0.80
DOSE_DENSITY_LOWERINGS = 3
DOSE_DENSITY_DAYS = 14

HELPING = "helping"
HURTING = "hurting"
CANT_TELL = "can't tell yet"


def log_loss(p: float, y: float) -> float:
    q = min(max(float(p), CLIP[0]), CLIP[1])
    return -(y * math.log(q) + (1.0 - y) * math.log(1.0 - q))


def brier(p: float, y: float) -> float:
    return (float(p) - float(y)) ** 2


def _seed(text: str) -> int:
    import hashlib

    return int.from_bytes(hashlib.sha256(text.encode()).digest()[:8], "big")


def bootstrap_interval(values: Sequence[float], *, samples: int = BOOTSTRAP_SAMPLES, seed: str = BOOTSTRAP_SEED,
                       level: float = 0.95) -> dict[str, Any]:
    """The percentile bootstrap of a mean (field §7.4's rule as a monitor; D9's margin 0)."""

    data = np.asarray(list(values), dtype=float)
    if not len(data):
        return {"n": 0, "mean": None, "ci": None}
    rng = np.random.default_rng(_seed(seed))
    means = data[rng.integers(0, len(data), (samples, len(data)))].mean(axis=1)
    tail = (1.0 - level) / 2.0
    return {"n": int(len(data)), "mean": float(data.mean()),
            "ci": [float(np.quantile(means, tail)), float(np.quantile(means, 1.0 - tail))]}


def confidence_sequence(differences: Sequence[float], *, ranges: Sequence[tuple[float, float]] | None = None,
                        bound: float = LOG_LOSS_BOUND, alpha: float = ALPHA) -> dict[str, Any]:
    """An anytime-valid confidence sequence for the mean of differences: the predictable plug-in betting sequence
    (hedged capital, Waudby-Smith & Ramdas 2024, "Estimating means of bounded random variables by betting", JRSS-B
    86(1); their PrPl-EB bets) on each increment's predictable range ``[a_i, b_i]``.

    For every candidate mean ``m`` two capital processes bet on the increments, ``K⁺ = Π(1 + λ⁺_i(X_i − m))`` and
    ``K⁻ = Π(1 − λ⁻_i(X_i − m))``; ``m`` leaves the sequence once ``max(θK⁺, (1 − θ)K⁻)`` has reached ``1/α`` at
    any time (Ville's inequality makes that a time-uniform level-α test of ``m``, and the sequence is the running
    intersection). The pre-registered parameters are the published method's (amendment A18 of
    ``docs/reviews/adaptive-difficulty-ad23.md``): ``θ = ½`` (:data:`HEDGE_THETA`); the bet
    ``λ_i = sqrt(2 log(2/α) / (σ̂²_{i−1} · i · log(1 + i)))`` with the running variance's prior term, the paper's
    ``1/4`` on [0, 1], rescaled to the first row's squared half-range; each bet truncated at
    :data:`BET_CAP` of its positivity limit (``1/(m − a_i)`` for ``λ⁺``, ``1/(b_i − m)`` for ``λ⁻``). Every
    quantity a bet reads is known before its increment (the ranges are predictable), so the guarantee holds under
    any drift of the ranges, which the earlier data-tuned normal mixture lost (modelling-paper-findings-triage.md,
    finding 8). A log-loss difference's range is the two values it can take given both forecasts, known before the
    outcome (amendment A7); without ``ranges`` every increment's is ``[−bound, bound]``. Candidate means lie on
    :data:`MEAN_GRID_POINTS` evenly spaced points across the ranges' hull, plus 0 exactly (the resolution of the
    reported endpoints, not a modelling choice), so whether 0 is excluded is decided exactly. Watching it
    continuously is honest."""

    values = np.asarray(list(differences), dtype=float)
    n = len(values)
    if n == 0:
        return {"n": 0, "mean": None, "lower": None, "upper": None, "method": SEQUENCE_VERSION}
    if ranges is None:
        values = np.clip(values, -bound, bound)
        lows, highs = np.full(n, -float(bound)), np.full(n, float(bound))
    else:
        edges = np.asarray(list(ranges), dtype=float).reshape(n, 2)
        lows, highs = np.minimum(edges[:, 0], edges[:, 1]), np.maximum(edges[:, 0], edges[:, 1])
    lo, hi = float(lows.min()), float(highs.max())
    grid = np.union1d(np.linspace(lo, hi, MEAN_GRID_POINTS), [0.0] if lo <= 0.0 <= hi else [])
    half = np.maximum((highs - lows) / 2.0, 1e-12)
    # The predictable plug-in bet (the paper's PrPl-EB): ``μ̂_t = (μ₀ + Σ_{i≤t} X_i)/(t + 1)``,
    # ``σ̂²_t = (σ₀² + Σ_{i≤t} (X_i − μ̂_i)²)/(t + 1)``, and increment ``t`` bets with ``σ̂²_{t−1}``; the priors are the
    # paper's 1/2 and 1/4 on [0, 1], read on the first row's range (its midpoint and squared half-range).
    t = np.arange(1, n + 1, dtype=float)
    mean_through = (0.5 * (lows[0] + highs[0]) + np.cumsum(values)) / (t + 1.0)
    var_through = (half[0] ** 2 + np.cumsum((values - mean_through) ** 2)) / (t + 1.0)
    var_before = np.concatenate(([half[0] ** 2], var_through[:-1]))
    bet = np.sqrt(2.0 * math.log(2.0 / alpha) / (var_before * t * np.log1p(t)))
    gap = values[:, None] - grid[None, :]
    with np.errstate(divide="ignore"):
        up_limit = np.where(grid[None, :] > lows[:, None], 1.0 / (grid[None, :] - lows[:, None]), np.inf)
        down_limit = np.where(highs[:, None] > grid[None, :], 1.0 / (highs[:, None] - grid[None, :]), np.inf)
    up = np.minimum(bet[:, None], BET_CAP * up_limit)
    down = np.minimum(bet[:, None], BET_CAP * down_limit)
    log_up = np.cumsum(np.log1p(up * gap), axis=0)
    log_down = np.cumsum(np.log1p(-down * gap), axis=0)
    hedged = np.maximum(math.log(HEDGE_THETA) + log_up, math.log(1.0 - HEDGE_THETA) + log_down)
    kept = grid[np.max(hedged, axis=0) < math.log(1.0 / alpha)]
    mean = float(values.mean())
    lower, upper = (float(kept.min()), float(kept.max())) if kept.size else (mean, mean)
    return {"n": n, "mean": mean, "lower": lower, "upper": upper, "half_width": (upper - lower) / 2.0,
            "method": SEQUENCE_VERSION}


def verdict(sequence: Mapping[str, Any]) -> str:
    """"helping" when the challenger's loss is below the comparator's throughout the
    sequence, "hurting" when above, else "can't tell yet" (the difference is challenger - comparator)."""

    if not sequence.get("n"):
        return CANT_TELL
    if sequence["upper"] < 0:
        return HELPING
    if sequence["lower"] > 0:
        return HURTING
    return CANT_TELL


def honest_line(subject: str, verdict_value: str, n: int) -> str:
    return f"{subject}: {verdict_value} ({n} first attempts)"


def reliability(predictions: Sequence[float], outcomes: Sequence[float], bins: int = 10) -> list[dict[str, Any]]:
    p = np.asarray(predictions, dtype=float)
    y = np.asarray(outcomes, dtype=float)
    out = []
    for i in range(bins):
        low, high = i / bins, (i + 1) / bins
        mask = (p >= low) & ((p < high) if i < bins - 1 else (p <= high))
        if mask.any():
            out.append({"bin": [low, high], "n": int(mask.sum()), "mean_p": float(p[mask].mean()),
                        "realized": float(y[mask].mean())})
    return out


def band_region_error(predictions: Sequence[float], outcomes: Sequence[float]) -> float | None:
    """The count-weighted mean |mean prediction - realized| over [0.6,0.7), [0.7,0.8), [0.8,0.9]."""

    p = np.asarray(predictions, dtype=float)
    y = np.asarray(outcomes, dtype=float)
    total = 0
    weighted = 0.0
    for index, (low, high) in enumerate(BAND_REGION_BINS):
        mask = (p >= low) & ((p < high) if index < len(BAND_REGION_BINS) - 1 else (p <= high))
        if mask.any():
            total += int(mask.sum())
            weighted += mask.sum() * abs(float(p[mask].mean()) - float(y[mask].mean()))
    return None if total == 0 else weighted / total


def wilson(failures: int, n: int, z: float = 1.96) -> list[float] | None:
    if n <= 0:
        return None
    phat = failures / n
    denom = 1.0 + z * z / n
    centre = (phat + z * z / (2 * n)) / denom
    half = z * math.sqrt(phat * (1 - phat) / n + z * z / (4 * n * n)) / denom
    return [max(0.0, centre - half), min(1.0, centre + half)]


@dataclass(frozen=True)
class Flag:
    name: str
    fires: bool
    recommends: str
    detail: Mapping[str, Any]

    def as_dict(self) -> dict[str, Any]:
        return {"flag": self.name, "fires": self.fires, "recommends": self.recommends, "detail": dict(self.detail)}


FLAG_SWITCHES = {
    "sharing_worse_than_topic_only": "promoted_predictor = false",
    "coupling_worse_than_uniform": "learned_coupling = false",
    "reading_worse_than_no_reading": "reading_opportunities = false",
    "verdicts_worse_than_no_verdicts": "reading_self_check = false",
    # Teacher TE3a (spec_teacher_v1 rev 5 §14.2): reported only while lesson opportunities are live.
    "lessons_worse_than_no_lessons": "lesson_opportunities = false",
    "readiness_miscalibrated": "promoted_predictor = false",
    "band_missed": "selection = false",
    "dose_offers_a_burden": "reading_dose_offers = false",
}


def comparison_flag(name: str, differences: Sequence[float],
                    ranges: Sequence[tuple[float, float]] | None = None) -> Flag:
    """Fires when the live model is worse (its loss minus the comparator's), the sequence excluding 0."""

    sequence = confidence_sequence(differences, ranges=ranges)
    return Flag(name, verdict(sequence) == HURTING, FLAG_SWITCHES[name], sequence)


def readiness_flag(errors: Sequence[float | None]) -> Flag:
    """Band-region reliability error of ``@subject`` above 0.05 in two consecutive reports."""

    recent = [e for e in errors if e is not None][-2:]
    fires = len(recent) == 2 and all(e > READINESS_ERROR_LIMIT for e in recent)
    return Flag("readiness_miscalibrated", fires, FLAG_SWITCHES["readiness_miscalibrated"],
                {"errors": list(recent), "limit": READINESS_ERROR_LIMIT})


def band_missed_flag(outcomes: Sequence[float]) -> Flag:
    """Realized success on AD-selected practice outside 0.60-0.88 over (at least) 200 selections."""

    window = list(outcomes)[-BAND_MISSED_AFTER:]
    rate = float(np.mean(window)) if window else None
    fires = len(window) >= BAND_MISSED_AFTER and rate is not None and not (BAND_MISSED[0] <= rate <= BAND_MISSED[1])
    return Flag("band_missed", fires, FLAG_SWITCHES["band_missed"],
                {"n": len(window), "realized": rate, "range": list(BAND_MISSED)})


def dose_burden_flag(delivered: Sequence[Mapping[str, Any]], density_lowerings: Sequence[str],
                     *, now: str) -> Flag:
    """Of the last 30 delivered extra offers at least 80% dismissed; or the cue density lowered within a
    visit after an offer three times in 14 days."""

    from learnloop.clock import parse_utc

    last = list(delivered)[-DOSE_DISMISS_WINDOW:]
    dismissed = sum(1 for row in last if row.get("dismissed"))
    share = dismissed / len(last) if last else None
    now_dt = parse_utc(now)
    recent = [stamp for stamp in density_lowerings
              if now_dt is not None and (parsed := parse_utc(stamp)) is not None
              and 0 <= (now_dt - parsed).total_seconds() <= DOSE_DENSITY_DAYS * 86400]
    fires = (len(last) >= DOSE_DISMISS_WINDOW and share is not None and share >= DOSE_DISMISS_SHARE) or \
        len(recent) >= DOSE_DENSITY_LOWERINGS
    return Flag("dose_offers_a_burden", fires, FLAG_SWITCHES["dose_offers_a_burden"],
                {"delivered": len(last), "dismissed_share": share, "density_lowerings_14d": len(recent)})


def log_loss_difference(p_challenger: float, p_comparator: float, y: float) -> tuple[float, tuple[float, float]]:
    """The challenger's log loss minus the comparator's, and the two values it could take (its
    predictable range: both forecasts are fixed before the outcome)."""

    def at(outcome: float) -> float:
        return log_loss(p_challenger, outcome) - log_loss(p_comparator, outcome)

    low, high = sorted((at(0.0), at(1.0)))
    return at(float(y)), (low, high)


def difference_terms(records: Iterable[Mapping[str, Any]], challenger: str, comparator: str, *,
                     split: str | None = None) -> tuple[list[float], list[tuple[float, float]]]:
    """Per scored record, the log-loss difference and its predictable range (the split's records)."""

    values: list[float] = []
    ranges: list[tuple[float, float]] = []
    for record in records:
        if split is not None and not record.get(split):
            continue
        p = record["p"]
        if challenger not in p or comparator not in p or p[challenger] is None or p[comparator] is None:
            continue
        value, bounds = log_loss_difference(p[challenger], p[comparator], float(record["y"]))
        values.append(value)
        ranges.append(bounds)
    return values, ranges


def differences(records: Iterable[Mapping[str, Any]], challenger: str, comparator: str, *,
                split: str | None = None) -> list[float]:
    """Per scored record, the challenger's log loss minus the comparator's (the split's records only)."""

    return difference_terms(records, challenger, comparator, split=split)[0]


__all__ = [
    "ALPHA",
    "BET_CAP",
    "HEDGE_THETA",
    "MEAN_GRID_POINTS",
    "SEQUENCE_VERSION",
    "BAND_MISSED",
    "CANT_TELL",
    "CLIP",
    "FLAG_SWITCHES",
    "Flag",
    "HELPING",
    "HURTING",
    "LOG_LOSS_BOUND",
    "band_missed_flag",
    "band_region_error",
    "bootstrap_interval",
    "brier",
    "comparison_flag",
    "confidence_sequence",
    "difference_terms",
    "differences",
    "dose_burden_flag",
    "honest_line",
    "log_loss",
    "log_loss_difference",
    "readiness_flag",
    "reliability",
    "verdict",
    "wilson",
]
