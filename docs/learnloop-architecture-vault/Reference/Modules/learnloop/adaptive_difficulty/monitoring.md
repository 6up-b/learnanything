---
title: "learnloop.adaptive_difficulty.monitoring"
type: "module-reference"
status: "current"
refactor_status: "ACTIVE"
version: "1.0.0"
source_path: "src/learnloop/adaptive_difficulty/monitoring.py"
source_paths:
  - "src/learnloop/adaptive_difficulty/monitoring.py"
generated: true
generated_at: "2026-11-02"
package: "learnloop.adaptive_difficulty"
layer: "domain"
concepts:
  - "Architecture Overview"
workflows:
  - "Initialize a Vault"
  - "Start a Learning Cycle"
aliases:
  - "learnloop.adaptive_difficulty.monitoring module"
  - "src/learnloop/adaptive_difficulty/monitoring.py"
tags:
  - "docs/module"
  - "architecture/reference"
  - "refactor/active"
  - "layer/domain"
  - "package/learnloop-adaptive-difficulty"
---

# `learnloop.adaptive_difficulty.monitoring`

> [!info] Generated source reference
> Facts in this note are generated from the Python AST and repository tests, at the commit in [[Reference/_generated|Generated Reference Provenance]]. Purpose and change guidance are conservative inferences from those facts. Regenerate with `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_generate.py`; do not hand-edit generated sections.

Up: [[Reference/Modules/learnloop/adaptive_difficulty/_package|learnloop.adaptive_difficulty]] · Root: [[Module Catalog]] · Jump to [[#Public API|API]], [[#Who imports or calls it|callers]], [[#Tests that define behavior|tests]], or [[#Modification guidance|change guidance]].

## Why this module exists

`learnloop.adaptive_difficulty.monitoring` exists within [[Reference/Modules/learnloop/adaptive_difficulty/_package|learnloop.adaptive_difficulty]] to own the behavior summarized by its module contract: Monitoring, never gating (spec_adaptive_difficulty_v1 §10.4, D3): scores, sequences, honest lines, auto-flags.

The authoritative system-level explanation remains in [[Architecture Overview]]; this note records where this source module participates rather than restating those concepts.

^module-purpose

## Source facts

| Fact | Value |
|---|---|
| Source | [src/learnloop/adaptive_difficulty/monitoring.py](../../../../../../src/learnloop/adaptive_difficulty/monitoring.py) |
| Source lines | 400 |
| Owning package | [[Reference/Modules/learnloop/adaptive_difficulty/_package|learnloop.adaptive_difficulty]] |
| Architecture layer | `domain` |
| Refactor status | `ACTIVE` |

## Public API

- `log_loss(p: float, y: float) -> float` ([source](../../../../../../src/learnloop/adaptive_difficulty/monitoring.py), line 45)
- `brier(p: float, y: float) -> float` ([source](../../../../../../src/learnloop/adaptive_difficulty/monitoring.py), line 50)
- `bootstrap_interval(values: Sequence[float], *, samples: int=BOOTSTRAP_SAMPLES, seed: str=BOOTSTRAP_SEED, level: float=0.95) -> dict[str, Any]` ([source](../../../../../../src/learnloop/adaptive_difficulty/monitoring.py), line 60) — The percentile bootstrap of a mean (field §7.4's rule as a monitor; D9's margin 0).
- `confidence_sequence(differences: Sequence[float], *, ranges: Sequence[tuple[float, float]] | None=None, bound: float=LOG_LOSS_BOUND, alpha: float=ALPHA) -> dict[str, Any]` ([source](../../../../../../src/learnloop/adaptive_difficulty/monitoring.py), line 125) — An anytime-valid confidence sequence for the running average of the differences' conditional means, ``(1/n) Σ E[X_i | F_{i−1}]`` (amendment A19 of ``docs/reviews/adaptive-difficulty-ad23.md``).
- `completed_prefix(records: Sequence[Any], unresolved: Sequence[tuple[str, str]]) -> tuple[list[Any], dict[str, Any]]` ([source](../../../../../../src/learnloop/adaptive_difficulty/monitoring.py), line 194) — The records a sequence may read: those strictly before the first position whose outcome is not yet known, in the ledger's order ``(created_at, attempt_id)`` (amendment A19).
- `verdict(sequence: Mapping[str, Any]) -> str` ([source](../../../../../../src/learnloop/adaptive_difficulty/monitoring.py), line 208) — "helping" when the challenger's loss is below the comparator's throughout the sequence, "hurting" when above, else "can't tell yet" (the difference is challenger - comparator).
- `honest_line(subject: str, verdict_value: str, n: int) -> str` ([source](../../../../../../src/learnloop/adaptive_difficulty/monitoring.py), line 221)
- `reliability(predictions: Sequence[float], outcomes: Sequence[float], bins: int=10) -> list[dict[str, Any]]` ([source](../../../../../../src/learnloop/adaptive_difficulty/monitoring.py), line 225)
- `band_region_error(predictions: Sequence[float], outcomes: Sequence[float]) -> float | None` ([source](../../../../../../src/learnloop/adaptive_difficulty/monitoring.py), line 238) — The count-weighted mean |mean prediction - realized| over [0.6,0.7), [0.7,0.8), [0.8,0.9].
- `wilson(failures: int, n: int, z: float=1.96) -> list[float] | None` ([source](../../../../../../src/learnloop/adaptive_difficulty/monitoring.py), line 253)
- `class Flag` ([source](../../../../../../src/learnloop/adaptive_difficulty/monitoring.py), line 264)
  - `as_dict(self) -> dict[str, Any]` (line 270; public)
- `comparison_flag(name: str, differences: Sequence[float], ranges: Sequence[tuple[float, float]] | None=None) -> Flag` ([source](../../../../../../src/learnloop/adaptive_difficulty/monitoring.py), line 287) — Fires when the live model is worse (its loss minus the comparator's), the sequence excluding 0.
- `readiness_flag(errors: Sequence[float | None]) -> Flag` ([source](../../../../../../src/learnloop/adaptive_difficulty/monitoring.py), line 295) — Band-region reliability error of ``@subject`` above 0.05 in two consecutive reports.
- `band_missed_flag(outcomes: Sequence[float]) -> Flag` ([source](../../../../../../src/learnloop/adaptive_difficulty/monitoring.py), line 304) — Realized success on AD-selected practice outside 0.60-0.88 over (at least) 200 selections.
- `dose_burden_flag(delivered: Sequence[Mapping[str, Any]], density_lowerings: Sequence[str], *, now: str) -> Flag` ([source](../../../../../../src/learnloop/adaptive_difficulty/monitoring.py), line 314) — Of the last 30 delivered extra offers at least 80% dismissed; or the cue density lowered within a visit after an offer three times in 14 days.
- `log_loss_difference(p_challenger: float, p_comparator: float, y: float) -> tuple[float, tuple[float, float]]` ([source](../../../../../../src/learnloop/adaptive_difficulty/monitoring.py), line 334) — The challenger's log loss minus the comparator's, and the two values it could take (its predictable range: both forecasts are fixed before the outcome).
- `difference_terms(records: Iterable[Mapping[str, Any]], challenger: str, comparator: str, *, split: str | None=None) -> tuple[list[float], list[tuple[float, float]]]` ([source](../../../../../../src/learnloop/adaptive_difficulty/monitoring.py), line 345) — Per scored record, the log-loss difference and its predictable range (the split's records).
- `differences(records: Iterable[Mapping[str, Any]], challenger: str, comparator: str, *, split: str | None=None) -> list[float]` ([source](../../../../../../src/learnloop/adaptive_difficulty/monitoring.py), line 363) — Per scored record, the challenger's log loss minus the comparator's (the split's records only).

### Module constants

- `CLIP` ([src/learnloop/adaptive_difficulty/monitoring.py](../../../../../../src/learnloop/adaptive_difficulty/monitoring.py), line 19)
- `LOG_LOSS_BOUND` ([src/learnloop/adaptive_difficulty/monitoring.py](../../../../../../src/learnloop/adaptive_difficulty/monitoring.py), line 20)
- `ALPHA` ([src/learnloop/adaptive_difficulty/monitoring.py](../../../../../../src/learnloop/adaptive_difficulty/monitoring.py), line 21)
- `SEQUENCE_VERSION` ([src/learnloop/adaptive_difficulty/monitoring.py](../../../../../../src/learnloop/adaptive_difficulty/monitoring.py), line 27)
- `RHO_GRID` ([src/learnloop/adaptive_difficulty/monitoring.py](../../../../../../src/learnloop/adaptive_difficulty/monitoring.py), line 28)
- `BOOTSTRAP_SAMPLES` ([src/learnloop/adaptive_difficulty/monitoring.py](../../../../../../src/learnloop/adaptive_difficulty/monitoring.py), line 29)
- `BOOTSTRAP_SEED` ([src/learnloop/adaptive_difficulty/monitoring.py](../../../../../../src/learnloop/adaptive_difficulty/monitoring.py), line 30)
- `BAND_REGION_BINS` ([src/learnloop/adaptive_difficulty/monitoring.py](../../../../../../src/learnloop/adaptive_difficulty/monitoring.py), line 31)
- `READINESS_ERROR_LIMIT` ([src/learnloop/adaptive_difficulty/monitoring.py](../../../../../../src/learnloop/adaptive_difficulty/monitoring.py), line 32)
- `BAND_MISSED` ([src/learnloop/adaptive_difficulty/monitoring.py](../../../../../../src/learnloop/adaptive_difficulty/monitoring.py), line 33)
- `BAND_MISSED_AFTER` ([src/learnloop/adaptive_difficulty/monitoring.py](../../../../../../src/learnloop/adaptive_difficulty/monitoring.py), line 34)
- `DOSE_DISMISS_WINDOW` ([src/learnloop/adaptive_difficulty/monitoring.py](../../../../../../src/learnloop/adaptive_difficulty/monitoring.py), line 35)
- `DOSE_DISMISS_SHARE` ([src/learnloop/adaptive_difficulty/monitoring.py](../../../../../../src/learnloop/adaptive_difficulty/monitoring.py), line 36)
- `DOSE_DENSITY_LOWERINGS` ([src/learnloop/adaptive_difficulty/monitoring.py](../../../../../../src/learnloop/adaptive_difficulty/monitoring.py), line 37)
- `DOSE_DENSITY_DAYS` ([src/learnloop/adaptive_difficulty/monitoring.py](../../../../../../src/learnloop/adaptive_difficulty/monitoring.py), line 38)
- `HELPING` ([src/learnloop/adaptive_difficulty/monitoring.py](../../../../../../src/learnloop/adaptive_difficulty/monitoring.py), line 40)
- `HURTING` ([src/learnloop/adaptive_difficulty/monitoring.py](../../../../../../src/learnloop/adaptive_difficulty/monitoring.py), line 41)
- `CANT_TELL` ([src/learnloop/adaptive_difficulty/monitoring.py](../../../../../../src/learnloop/adaptive_difficulty/monitoring.py), line 42)
- `REJECTION_MARGIN` ([src/learnloop/adaptive_difficulty/monitoring.py](../../../../../../src/learnloop/adaptive_difficulty/monitoring.py), line 76)
- `FLAG_SWITCHES` ([src/learnloop/adaptive_difficulty/monitoring.py](../../../../../../src/learnloop/adaptive_difficulty/monitoring.py), line 274)

### Explicit exports

`__all__` declares:

- `ALPHA`
- `BAND_MISSED`
- `CANT_TELL`
- `CLIP`
- `FLAG_SWITCHES`
- `Flag`
- `HELPING`
- `HURTING`
- `LOG_LOSS_BOUND`
- `REJECTION_MARGIN`
- `RHO_GRID`
- `SEQUENCE_VERSION`
- `band_missed_flag`
- `band_region_error`
- `bootstrap_interval`
- `brier`
- `comparison_flag`
- `completed_prefix`
- `confidence_sequence`
- `difference_terms`
- `differences`
- `dose_burden_flag`
- `honest_line`
- `log_loss`
- `log_loss_difference`
- `readiness_flag`
- `reliability`
- `verdict`
- `wilson`

## Internal implementation anchors

- `_seed(text: str) -> int` ([source](../../../../../../src/learnloop/adaptive_difficulty/monitoring.py), line 54)
- `_log_mixture(s: np.ndarray | float, variance: np.ndarray | float, scale: float=1.0) -> np.ndarray` ([source](../../../../../../src/learnloop/adaptive_difficulty/monitoring.py), line 79) — ``log M`` of the two-sided normal mixture over :data:`RHO_GRID` at sum ``s`` and variance process ``variance``: ``log Σ_k (1/K) sqrt(ρ_k/(V + ρ_k)) exp(s²/(2(V + ρ_k)))`` (Howard et al.
- `_checked(differences: Sequence[float], ranges: Sequence[tuple[float, float]] | None, bound: float) -> tuple[np.ndarray, np.ndarray, np.ndarray]` ([source](../../../../../../src/learnloop/adaptive_difficulty/monitoring.py), line 98)
- `_down(x: float, slack: float) -> float` ([source](../../../../../../src/learnloop/adaptive_difficulty/monitoring.py), line 117)
- `_up(x: float, slack: float) -> float` ([source](../../../../../../src/learnloop/adaptive_difficulty/monitoring.py), line 121)

## Who imports or calls it

> [!note] Static evidence boundary
> “Calls” below means a direct call through a statically imported name that the AST can resolve. Registry, entry-point, reflection, and string-based dispatch can add runtime consumers.

- [[Reference/Modules/learnloop/adaptive_difficulty/report|learnloop.adaptive_difficulty.report]] — imports `module`; statically calls `band_missed_flag`, `band_region_error`, `bootstrap_interval`, `comparison_flag`, `completed_prefix`, `confidence_sequence`, `difference_terms`, `dose_burden_flag`, `honest_line`, `log_loss`, `readiness_flag`, `reliability`, `verdict`, `wilson`
- [[Reference/Modules/learnloop/adaptive_difficulty/scoring|learnloop.adaptive_difficulty.scoring]] — imports `module`; statically calls `confidence_sequence`, `log_loss_difference`
- [[Reference/Modules/learnloop/sim/ad_gates|learnloop.sim.ad_gates]] — imports `module`; statically calls `band_missed_flag`, `band_region_error`, `comparison_flag`, `dose_burden_flag`, `log_loss_difference`, `readiness_flag`
- [[Reference/Modules/learnloop/sim/ad_synthetic|learnloop.sim.ad_synthetic]] — imports `module`; statically calls `comparison_flag`, `log_loss_difference`

## Dependencies

### LearnLoop dependencies

- [[Reference/Modules/learnloop/clock|learnloop.clock]] — imports `parse_utc`; calls `parse_utc`

### Platform and third-party dependencies

- Standard library: `__future__`, `collections`, `dataclasses`, `hashlib`, `math`, `typing`
- Third party: `numpy`

## Larger workflow participation

Use this module in context through:

- [[Initialize a Vault]]
- [[Start a Learning Cycle]]

Static participation evidence comes from [[Reference/Modules/learnloop/adaptive_difficulty/report|learnloop.adaptive_difficulty.report]], [[Reference/Modules/learnloop/adaptive_difficulty/scoring|learnloop.adaptive_difficulty.scoring]], [[Reference/Modules/learnloop/sim/ad_gates|learnloop.sim.ad_gates]], [[Reference/Modules/learnloop/sim/ad_synthetic|learnloop.sim.ad_synthetic]].

The workflow notes own end-to-end sequencing; this reference owns only the module-level source map, contracts, and change surface.

## Tests that define behavior

- [tests/test_ad23_sim.py](../../../../../../tests/test_ad23_sim.py) — direct import
  - `test_auto_flags_stay_quiet_and_the_rule_flags_fire`
- [tests/test_ad3_monitoring.py](../../../../../../tests/test_ad3_monitoring.py) — direct import
  - `test_confidence_sequence_is_anytime_valid_under_the_null`
  - `test_honest_verdicts_follow_the_sequence`
  - `test_monitoring_applies_field_rule_as_monitor_never_gate`
- [tests/test_modelling_findings_monitoring.py](../../../../../../tests/test_modelling_findings_monitoring.py) — direct import
  - `test_08_a_held_grade_in_a_seeded_vault_cuts_the_prefix`
  - `test_08_cancellation_and_overflow_fail_closed`
  - `test_08_completed_prefix_cuts_before_any_split_filters`
  - `test_08_continuous_monitoring_covers_each_flags_running_average_under_twin_forecasts`
  - `test_08_held_failures_cannot_make_resolved_successes_look_like_harm`
  - `test_08_invalid_rows_are_refused_not_clipped`
  - `test_08_the_forecast_audits_paired_interval_is_descriptive`
  - `test_08_the_returned_intervals_match_the_mixture_and_the_exact_inversion_along_whole_paths`
  - `test_08_the_reviews_counterexamples_are_covered`
  - `test_08_the_sequence_covers_the_running_average_at_every_step_in_at_least_95_percent_of_adverse_null_runs`

## Modification guidance

- Make changes here when the responsibility remains monitoring within learnloop.adaptive_difficulty; otherwise move the behavior to its owning boundary.
- Run the directly importing tests below, then the architecture/import-linter checks when imports or public ownership change.
- Treat `__all__` as an intentional compatibility surface and update consumers and documentation when it changes.

### Regeneration and review checklist

1. Modify [src/learnloop/adaptive_difficulty/monitoring.py](../../../../../../src/learnloop/adaptive_difficulty/monitoring.py) and its owning tests.
2. Regenerate [[Module Catalog]] so imports, symbols, source provenance, and test anchors remain current.
3. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_validate.py`.
4. If ownership or workflow behavior changed, update the linked canonical concept or workflow note—not a duplicate explanation here.
