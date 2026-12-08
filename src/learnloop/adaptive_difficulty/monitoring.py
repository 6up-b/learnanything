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
#: The confidence sequence's method and its pre-registered grid (amendment A19; :func:`confidence_sequence`): the
#: normal mixture's ρ on a fixed geometric grid, 10⁻³ to about 4.2·10³ in steps of 4, equal weights. A local choice
#: (not a published default), fixed before any data: its top covers about 150 rows at the log-loss half-range bound
#: (5.30² · 150 ≈ 4.2·10³), its bottom a variance process of a few rows of nearly agreeing forecasts.
SEQUENCE_VERSION = "normal_mixture_rho_grid_v1"
RHO_GRID = tuple(1e-3 * 4.0 ** k for k in range(12))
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


def _log_mixture(s: np.ndarray | float, variance: np.ndarray | float) -> np.ndarray:
    """``log M`` of the two-sided normal mixture over :data:`RHO_GRID` at sum ``s`` and variance process ``variance``:
    ``log Σ_k (1/K) sqrt(ρ_k/(V + ρ_k)) exp(s²/(2(V + ρ_k)))`` (Howard et al. 2021's normal mixture, mixed over a
    fixed grid, still a nonnegative supermartingale under any conditional means)."""

    rho = np.asarray(RHO_GRID)
    s = np.asarray(s, dtype=float)[..., None]
    v = np.asarray(variance, dtype=float)[..., None]
    terms = 0.5 * np.log(rho / (v + rho)) + s * s / (2.0 * (v + rho)) - math.log(len(rho))
    top = terms.max(axis=-1)
    return top + np.log(np.exp(terms - top[..., None]).sum(axis=-1))


def _checked(differences: Sequence[float], ranges: Sequence[tuple[float, float]] | None,
             bound: float) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    values = np.asarray(list(differences), dtype=float)
    n = len(values)
    if ranges is None:
        lows, highs = np.full(n, -float(bound)), np.full(n, float(bound))
    else:
        edges = np.asarray(list(ranges), dtype=float).reshape(n, 2)
        lows, highs = np.minimum(edges[:, 0], edges[:, 1]), np.maximum(edges[:, 0], edges[:, 1])
    if not (np.all(np.isfinite(values)) and np.all(np.isfinite(lows)) and np.all(np.isfinite(highs))):
        raise ValueError("confidence_sequence: a non-finite difference or range")
    outside = np.flatnonzero((values < lows) | (values > highs))
    if outside.size:
        i = int(outside[0])
        raise ValueError(f"confidence_sequence: row {i}'s difference {float(values[i])!r} lies outside its declared "
                         f"range [{float(lows[i])!r}, {float(highs[i])!r}]")
    return values, lows, highs


def confidence_sequence(differences: Sequence[float], *, ranges: Sequence[tuple[float, float]] | None = None,
                        bound: float = LOG_LOSS_BOUND, alpha: float = ALPHA) -> dict[str, Any]:
    """An anytime-valid confidence sequence for the running average of the differences' conditional means,
    ``(1/n) Σ E[X_i | F_{i−1}]`` (amendment A19 of ``docs/reviews/adaptive-difficulty-ad23.md``).

    Each difference lies in a range ``[a_i, b_i]`` known before it (a log-loss difference's two possible values given
    both forecasts, amendment A7; without ``ranges``, ``[−bound, bound]``), so ``X_i − μ_i`` is sub-Gaussian with
    variance proxy ``h_i² = ((b_i − a_i)/2)²`` (Hoeffding) whatever the conditional means ``μ_i``. The normal mixture
    (Robbins 1970; Howard, Ramdas, McAuliffe & Sekhon 2021, Ann. Statist. 49(2)) over the fixed grid
    :data:`RHO_GRID` is then a nonnegative supermartingale in ``S_n = Σ(X_i − μ_i)`` and ``V_n = Σ h_i²``, and Ville's
    inequality makes ``|S_n| < B(V_n)`` hold at every ``n`` at once with probability at least ``1 − α``, where
    ``B`` solves :func:`_log_mixture` ``= log(1/α)``. The interval is ``mean ± B/n``: two-sided, at the current ``n``
    only (no running intersection, since the target moves with ``n``), and ``B`` is bracketed by bisection and taken
    at the bracket's rejecting end, the endpoints then rounded outward, so it is never narrower than the exact one.

    A row with a non-finite difference or range, or a difference outside its declared range, is refused
    (``ValueError``): nothing is clipped. The interval depends on the rows only through ``Σ X_i`` and ``Σ h_i²``,
    so their order does not change it; what the guarantee needs from the caller is that whether and when a row enters
    does not depend on its outcome (callers' limits: amendment A19)."""

    values, lows, highs = _checked(differences, ranges, bound)
    n = len(values)
    if n == 0:
        return {"n": 0, "mean": None, "lower": None, "upper": None, "half_width": None, "method": SEQUENCE_VERSION}
    variance = float(np.sum(((highs - lows) / 2.0) ** 2))
    target = math.log(1.0 / alpha)
    inside, outside = 0.0, max(1.0, math.sqrt(variance))
    while float(_log_mixture(outside, variance)) < target:
        inside, outside = outside, 2.0 * outside
    for _ in range(200):
        middle = 0.5 * (inside + outside)
        if middle in (inside, outside):
            break
        if float(_log_mixture(middle, variance)) < target:
            inside = middle
        else:
            outside = middle
    mean = float(values.mean())
    half = outside / n
    lower = float(np.nextafter(mean - half, -np.inf))
    upper = float(np.nextafter(mean + half, np.inf))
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
    "BAND_MISSED",
    "CANT_TELL",
    "CLIP",
    "FLAG_SWITCHES",
    "Flag",
    "HELPING",
    "HURTING",
    "LOG_LOSS_BOUND",
    "RHO_GRID",
    "SEQUENCE_VERSION",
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
