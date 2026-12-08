# Adjudication of the Gemini modelling assessment's claims about the code (2026-12-08)

Subject: [`modelling-assessment-gemini-2026-12-08.md`](modelling-assessment-gemini-2026-12-08.md) ("the assessment"), at
`mvp-0.87` (this branch's base). Only its factual statements about what the code does are adjudicated here; its
opinions and verdicts are its own. Every verdict below was reached by reading `src/learnloop/` (and
`tests/goldens/effective_defaults.toml` for defaults); `docs/paper/` and the review records were used to find code and
to report what is already documented. Where it says "computed", a throwaway script imported the pure functions from
`src/` (no vault, no database, no model call, no test added); the numbers it printed are quoted.

"VERIFY #n" means item n of "Code observations for the owner" in `docs/paper/VERIFY.md` (the 22 known items), which is
the numbering the assessment uses.

## Summary

### Counts

241 claims adjudicated (235 table rows; row 3-24a–g counts as seven): **189 CONFIRMED**, **5 WRONG**, **37 PARTLY**,
**10 NOT CHECKED**. The same claim restated in several places (for example NEW-5 in §2, §9.1, §9.3 and Q1) is
adjudicated once per place, so the counts weigh repeated claims more than once.

### Claims found WRONG

| Id | Claim | What the code does | Effect on the assessment |
|---|---|---|---|
| 2-08 | Splitting `ν₀ = 2.0` over 12 cells makes the 25th-percentile `certainty_lcb` vary "dramatically" by confidence bucket | With the heuristic prior the LCB equals the point certainty `c₀ = 0.6958` in every bucket: 300 of 300 seeds for `unknown`, `low` and `high`, at least 299 of 300 for `medium` (computed with `robust_composition.certainty_lcb`). The tiny alphas make each drawn channel nearly a point mass, so drawn certainties sit near 1 (25th percentile of draws: 1.0 for `unknown`, 0.90 for `high`) and `min(c₀, quantile)` returns `c₀` | Removes the "spurious confidence-bucket noise" leg of component 2's reasons, of §9.1 item 3 and of §9.4 item 2 |
| 2-15 | A self-graded (or deterministic) full-marks attempt gets `m_P0 = 1.0` and certifies in one attempt | Every non-adjudicated grade goes through the same channel: `attempts._dual_write_grade_channel` dual-writes self, deterministic and model grades alike; `grade_resolution.resolve_grade` resolves provider `"self"` or `"deterministic"` to the global heuristic prior (r = 0.92); `canonical_projection.p0_effective_evidence_mass` has no grading-source branch. A self-graded or deterministic full-marks attempt banks at most `0.696·m_type`, exactly as a model grade does. Only an adjudicated anchor (`grade_resolution.append_adjudication`) reaches certainty 1 | Removes the "inverts grading reliability / self-grades get more authority than blind AI grades" argument (§2.4, §2.5, §2.6 item 2, §9.1 item 3, §9.4 item 2, NEW-5's second half, §10 Q1's premise) |
| 2-24 | Self-grades bypass the Dirichlet channel discount (`c₀ = 1.0`) | As 2-15. (The mastery EKF does treat them differently: `attempts._interpretation_variance` adds the channel's variance only for `ai`/`codex` grades, so a self-grade has zero interpretation noise there. That is the mastery path, not certification.) | As 2-15 |
| X-09 | Component 2's reason "injects spurious confidence-bucket noise" | As 2-08 | As 2-08 |
| 9-08 | §9.1 item 3: unfitted channel "injects spurious confidence-bucket variance … and silently grants more certification authority to unverified self-grades (1.0)" | As 2-08 and 2-15 | As above |

### Claims found PARTLY right (one line each; details in the tables)

- X-03: "flagship models run permanently on heuristic priors or dead branches": the grader channel can take an imported model (`learnloop calibration import`) and the follow-up gate reads `learnloop fit`'s fitted weights; the rest (EffectSlope, w17–w19, AD `memory.py`, coupling off) is as stated.
- X-04 / 9-15: "most logged propensities are never consumed": consumers exist that the assessment omits (Reader cue holdouts, lesson-suggestion arms, the FG1 floor, the stop coin's return slope); `ad_selections`, the hint chooser, the scheduler's queue exploration, the delayed-check tie draw, the vault-or-generated draw and the prefetch draw are logged with no estimator found.
- X-05: the five FSRS departures exist but are not "undocumented": the paper's §3 lists all five as built (and says upstream was not compared); the code comments only on w17–w19.
- X-07 / 2-03: "no fitter populates `grader_calibration_models`": true for fitting from the learner's data, but an externally fitted bundle can be imported (`ops/calibration.import_calibration_bundle`, status `simulation_validated`), and the table also holds seeded and persisted copies of heuristic models.
- X-08 / 9-07: the 0.696 cap is real but applies to every non-adjudicated grade, not to AI grades only.
- X-10 / 2-11: "silent dropping of `partial` reveals": the rule is as described, but it is documented (owner ruling, module comment) and the verdict is stored and quoted, not dropped.
- 1-07: the uncapped lapse stability is real and Gemini's arithmetic is right (0.358), but its example needs about 779,000 days of elapsed time; at default weights a lapse raises stability only from S = 0.212 after at least 542 days, by a negligible amount.
- 1-19: forgetting risk enters both the practice reward and the legacy priority, as said; the labels `P_legacy` / `R_OTHER` are the assessment's own.
- 1-20: queue exploration is off for the staged plan pool under the router, but Today's full list, the CLI and the TUI queues keep it.
- 2-12: the short-key race is real but is a recorded decision in `algorithm-mvp-0.86.md` (ledger RA-V-3); VERIFY #16 is a different item.
- 2-19: `EPISODE_REVEAL_BUDGET = 0.85` is in `diagnosis/remediation.py`, not `coldness_receipt.py`.
- 2-22: the cited examples of differing coldness rules are right; the count of twelve was not checked.
- 3-08: certification credit never decreases, as said; whether a failed delayed cold probe withdraws a certificate was not traced.
- 3-18: exam readiness's variance ignores uncertainty in p, as said; "unmeasured facets read 0.0" was not traced.
- 4-05: τ₀, κ and λ as stated; "a = 1.0" for AD was not traced.
- 4-07: 18 feature weights with prior variance 0.09 (two at 0.16), but the prior means range from −0.7 to 0.6, not ±0.5.
- 5-20: the preference weight's scale match is as stated; it is 0 because it is unfitted unless RO6's learned tail is on, not because of a prior.
- 6-01 / 9-09 / 10-Q3: G3-4 is true today for presentations whose card binds none of the locked labels (all five measured presentations on the owner's vault, 2026-11-20); it is not universal: a card with the label as a slot or alias, a bound confusable or a bound misconception does separate the hypotheses.
- 6-02: the probe coin is not a fallback for zero information gain; it exists for probes the router cannot value before they are written (G2 design decision 1). The ledger does say G3-4 bounds G2.
- 6-11: both valuation engines are live; which episode kinds go to which was not traced.
- 6-13: the gate weights are hand-set by default, but a `learnloop fit` set is read live.
- 7-06: the 50/50 draw is confirmed; the exam-class hold of generated checks was not traced.
- 8-01: the pooling grid has five points; "5 × 5 over (τ, σ)" was not traced.
- 9-14 (NEW-5): the cap is confirmed; the bucket-noise and self-grade halves are wrong.
- 9-16 (§9.4 item 3): `selection_rewards` also orders Today's full list, the CLI/TUI queues and the staged fallback, not only the router's top-6 support.
- 9-18 (§9.4 item 4): EffectSlope adds `α + β·f` with zero-mean `α`; it pulls toward the LLM's higher forecast only through `β`'s prior mean 0.2.
- 9-20 (§9.4 item 6): the "Dirichlet-card EVSI machinery" is not unused: the follow-up, teach-back, project-probe and episode sites run it by default.
- 9-23 (§9.5 item 3): as 2-03.
- 9-25 (§9.5 item 5): cue-holdout propensities are turned into a self-normalized IPS estimate (`reader/reader_report._holdout_estimate`); `ad_selections` and hint propensities are not.
- 10-Q1: "≥ 2 clean independent AI-graded surfaces" is right (or three repeats of one surface); "a single self-graded attempt certifies in 1" is wrong.
- 10-Q5: the two-bin collapse is a real defect; the κ₀ hand-over is documented design, not a bug.

### Effect on the eight component verdicts

No component verdict rests mainly on a claim found wrong.

- Component 2 ("sound with caveats") loses its bucket-noise caveat and the AI-versus-self argument made beside it (§2.4–§2.6). What remains is a deliberate, documented cap (`p0_effective_evidence_mass`'s docstring, ruling A) that applies to every non-adjudicated grade: certification needs two distinct surface groups (or three repeats of one) whatever the grader. That is an owner question (Q1, reframed below), not a grading asymmetry.
- Component 6 ("unsound for its purpose") stands on G3-4 (true under the stated condition, observed on every measured presentation, still open) and the EVSI exclusion (confirmed).
- Component 4's main new point, NEW-1, is confirmed and is worse at continuous monitoring than the assessment shows (simulation below).
- Component 1's "undocumented" is wrong, but the departures themselves are confirmed; the lapse case is negligible at default weights.
- Components 3, 5, 7 and 8 rest on claims confirmed here.

### New defects for the bug-candidate stage (not among VERIFY's 22)

| # | Where | Defect | Failing-test idea |
|---|---|---|---|
| D1 (NEW-1) | `adaptive_difficulty/dose_report.py: offer_effect` (inner `contrast`) | Each increment's Hoeffding range is conditioned on the realized arm, which is not predictable; at default propensities the expected variance proxy is 11.25 times too small, and the "tested by randomized offers" sequence excludes 0 on null data in 3–42% of continuously monitored runs (nominal ≤ 5%) | Null simulation with propensities `{none: 0.8, extra_worked_example: 0.1, extra_question: 0.1}` and Bernoulli(0.6) outcomes for every arm; monitor `offer_effect(rows[:m])["sequence"]` every 5 rows up to 200; assert the share of runs that ever exclude 0 is ≤ 0.05 (today about 0.37) |
| D2 (NEW-2) | `router_objective/weight.py: posterior` (and the estimator in `spec_router_objective_v1.md` §8.7) | With two 28-day bins the cluster variance has one degree of freedom (the two bin totals are equal and opposite) and enters a Normal likelihood as known; under a null effect `w` lands within 0.01 of a bound in 4–37% of runs (the noisier the scores, the lower), where a calibrated rule would do so in about 2.5% | Four scores of −0.5, two in each of two 28-day bins, the second bin's shifted by 1e-6: assert `weight(posterior(...).p)` stays within 0.05 of the prior 0.8 (computed today: posterior sd 3.5e-7, w = 0.1); or the seeded null simulation below, asserting the near-bound share at G = 2 is ≤ 0.05 |
| D3 | `scheduling/review_log.py: review_log_from_attempts` | Excludes only held grades: primed attempts, diagnostic/repair activity classes and K5-8 variant requests are chained as reviews, though `attempts._fsrs_review` applies no review for them (`causal_activity.eligible_for_fsrs`, `variant_request`). The FSRS fitter and the router's outcome replayer read this log, so they train on a state chain the live schedule never had | A primed attempt between two reviews of one item: assert the log marks it `applies_review = False` and that the fitter's chained state after the second review equals the item's live `practice_item_state` |
| D4 | `scheduling/intent/recall_targets.py: anchors_from_attempts` (`db/stores/intent_reads.attempts_for_anchor`) | Counts a K5-8 variant request (a `self_report` row named by `rung_variant_requests`) as the item's FSRS anchor, though since K5-8 the request "leaves the forgetting clock, memory state and due date as they were" (`attempts/replay_reading.withholds_review_as_variant_request`) | A reviewed attempt, then a variant request on the same item: assert the anchor is still the reviewed attempt |
| D5 | `attempts/attempts.py: _try_deterministic_grade` docstring vs `substrate/canonical_projection.py: p0_effective_evidence_mass` | The docstring says a deterministic grade (`grading_source = "deterministic"`, confidence 1.0) is one "the reliability resolver exempts from the calibration-channel discount"; certification applies the heuristic channel to it (provider `"deterministic"` resolves to the global prior, c ≤ 0.696). Either the docstring is stale or the exemption is missing; the owner decides which | A full-marks option-letter answer graded by `_try_deterministic_grade` on a fresh vault: assert its canonical cell's `direct_certification_credit` equals the attempt type's evidence mass (today about 0.696 of it) |
| D6 | `figures/prefetch_model.py: Model.decide` | The deciding Thompson draw is not among the 64 draws whose share is logged as the propensity, so a built decision can log propensity 0.0 (and an unbuilt one 1.0), which would give an infinite weight to any IPS reader | Seeded candidate whose EU sits near 0, a seed where the deciding draw builds and none of the 64 does: assert a built decision's propensity is > 0 |

D3 and D4 are claims the assessment makes (§1.3, §1.4) without listing them as new; D5 was found while tracing
NEW-5; D6 is the assessment's §8.6 point. NEW-3, NEW-4 and NEW-5 are not defects (next section).

### Design judgments for the owner (not defects)

- **NEW-3** (lesson gain `= γ × lesson-check mass` in the rollouts): confirmed, but labelled in the code as RO4's
  placeholder (`daily_plan/lesson_offer.check_mass`, the `rollouts` module docstring); every practice action is also
  valued as `γ × its evidence mass`. Whether to replace the placeholder by TE3a's lesson curve alone is a design call.
- **NEW-4** (FSRS departures): confirmed as built and documented in the paper's §3; whether to align with upstream (not
  compared here or in the paper) and whether a 1-point full-marks answer should rate `EASY` (S₀ = 8.2956 d) or `GOOD`
  (2.3065 d) are owner calls. The uncapped lapse is negligible at default weights.
- **NEW-5** (the 0.696 cap): the cap is deliberate (ruling A in `p0_effective_evidence_mass`'s docstring) and equal for
  every non-adjudicated grade. The owner question is Q1 reframed: should one clean cold attempt certify, for any
  grader, or is "two distinct surface groups" the intended bar, and should it then be explicit rather than a by-product
  of the heuristic prior's reliability 0.92?
- `partial` reveals moving nothing (owner ruling, mvp-0.86 Q1), the κ₀ hand-over and the inclusion of the mix's own
  stop offers (documented in `stop_coin`), AD's variance-only drift applied only at observation (AD has no forgetting
  by design; the router's combiner supplies FSRS), canonical beliefs without decay, the EKF consumers after mvp-0.71,
  EffectSlope at its prior, the latency-dependent draw count, the probe coin sharing the stop coin's rate (owner
  decision 2026-11-23): all confirmed as built and all design choices.

### Not checked, and why

Whole rows: 1-01 (a verbatim copy of upstream's weights: no network); 1-16 (fitted weights applied retroactively: not
traced); 3-05 (the variance-floor formula: constants confirmed, function not re-read); 3-24h (the knowledge-well
display: frontend); 4-15 (`ad_state` storage); 5-26 (the "nine sub-models" count is a framing); 6-05 and 6-15
(empirical rates that need a vault); 6-18 (an absence claim across the whole tree); 8-13 (prefetch pause accounting).
Parts of other rows, named in their evidence column: most often the comparison with upstream FSRS (1-03 to 1-07),
which needs the network and which the repo does not document; also 2-22's count, 3-08's withdrawal, 3-18's
unmeasured facets, 4-05's `a`, 7-06's exam-class hold and 8-01's grid shape.

## The consequential claims, in detail

### NEW-1: `dose_report.offer_effect`'s ranges (CONFIRMED; the badge is invalid under continuous monitoring)

**What the code does.** `offer_effect` builds Horvitz–Thompson increments
`Z_i = 1[A_i = v]·Y_i/p_v − 1[A_i = none]·Y_i/p_none` (`Y_i ∈ [0, 1]` the matured cold outcome) and passes, per row,
the range `(0, 1/p_v)` when the realized arm is `v`, `(−1/p_none, 0)` when it is `none`, and `(0, 0)` otherwise, to
`monitoring.confidence_sequence`, whose boundary uses `V_n = Σ((b_i − a_i)/2)²` and `ρ` tuned from the same
half-ranges. The comment says the range is "fixed by the draw, before the outcome".

**Why that is not a predictable range.** Hoeffding's lemma, and the normal-mixture boundary built on it, need each
range to be known before increment `i` is revealed (measurable with respect to `F_{i−1}`); the arm `A_i` is part of
increment `i`. Conditioning on `A_i` also moves the centre: `E[Z_i | A_i = v] = E[Y(v)]/p_v ≠ Δ`, so the increments
are not martingale differences around `Δ` under that larger filtration either. The predictable range for every row
with both propensities is `[−1/p_none, 1/p_v]` (an other-variant row's 0 lies inside it).

**The factor at the defaults.** `adaptive_difficulty.dose_floor = 0.1`, base all on `none`, so
`scheduling/randomization_layer.reading_dose_propensities` gives `π(none) = 0.8`, `π(extra) = 0.1` with three feasible
variants (`0.9 / 0.1` with two). Predictable half-range squared: `((1/0.1 + 1/0.8)/2)² = 31.640625`. The code's expected
half-range squared: `0.1·(10/2)² + 0.8·(1.25/2)² + 0.1·0 = 2.8125`. Ratio **11.25** (11.11 with two variants), so the
assessment's "> 11×" is right. Because `ρ` scales with the same half-ranges, the boundary's log term is scale-free and
the half-width is understated by about √11.25 ≈ 3.35.

**Seeded null simulation** (real `offer_effect`, no effect: every arm's outcome Bernoulli(p); the sequence read every 5
rows from row 10 to n, as the module's "watching it continuously is honest" allows; 300 runs per cell; "ever" = the
95% sequence excluded 0 at some read):

| n | p | code: excludes 0 at n | code: ever | predictable range: at n | predictable range: ever |
|---:|---:|---:|---:|---:|---:|
| 50 | 0.3 | 0.003 | 0.030 | 0.000 | 0.000 |
| 50 | 0.6 | 0.053 | 0.220 | 0.000 | 0.000 |
| 200 | 0.3 | 0.000 | 0.077 | 0.000 | 0.000 |
| 200 | 0.6 | 0.047 | 0.373 | 0.000 | 0.000 |
| 500 | 0.3 | 0.010 | 0.083 | 0.000 | 0.000 |
| 500 | 0.6 | 0.043 | 0.417 | 0.000 | 0.000 |

`dose_report.label` returns "tested by randomized offers" only when the sequence excludes 0 and agrees in sign with
the curve, so the label's false rate is at most the "ever" column (sign agreement removes only the exclusions of the
wrong sign). The pre-registered gate in `sim/ad_gates.py` ("confounding": `labelled_tested ≤ 0.05`) reads the label once
at the final n, where the code's rate here is 0–5.3%; that is why it does not catch the defect. With the predictable
range, every row's half-range is the same constant, which also fixes `ρ` for this caller (VERIFY #8 remains for the
log-loss callers). The complete-case filter (`row.outcome is None` rows skipped) is confirmed; whether it biases is a
design question.

### NEW-2: `router_objective/weight.py: posterior` (CONFIRMED; a real statistical defect, specified as built)

**What activates it.** Closed scores (windows closed before `at`) are grouped in consecutive `2·evaluation_window_days =
28`-day bins from the earliest decision; only bins holding a score count. With fewer than two such bins the prior
stands (`source = "prior_fewer_than_two_bins"`); with two or more the posterior forms.

**The estimator.** `v̂ = Σ_b (Σ_{i∈b}(D_i − D̄))² / n²`: the CR0 cluster-robust variance of the mean, bins as
clusters, with no `G/(G−1)` factor. It enters a Normal update as a known variance (`precision = 1/s₀² + 1/v̂`). At
`G = 2` the two bin totals are equal and opposite, so `v̂ = 2·g₁²/n²`, one squared difference of bin means: for equal
bins of iid scores with sd σ, `v̂ = (σ²/n)·χ²₁/2` (half the true variance in expectation, one degree of freedom). When
the data dominate the prior, the posterior's z-statistic is `√2·t₁`, so `w` sits within 0.01 of a bound
(`|z| > 2.24`) with probability `P(|t₁| > 1.585) ≈ 0.36`, where a calibrated z would give about 0.025.

**Seeded null simulation** (real `posterior` and `weight`, defaults `w₀ = 0.8`, `s₀ = 0.01`; n scores split evenly over
G bins; `R = σ²/(n·s₀²)`, the mean's sampling variance over the prior's; 4,000 runs per cell; "near bound": `w ≥ 0.89`
or `w ≤ 0.11`; "heavy": scores zero unless a check observed the use, `r = 0.05`, rescaled to sd σ):

| scores | G | n | R | near bound | abs(w − 0.8) ≥ 0.1 |
|---|---:|---:|---:|---:|---:|
| Gaussian | 2 | 100 | 1 | 0.354 | 0.469 |
| Gaussian | 2 | 100 | 100 | 0.186 | 0.193 |
| Gaussian | 2 | 100 | 1,000 | 0.114 | 0.123 |
| Gaussian | 2 | 100 | 10,000 | 0.073 | 0.069 |
| Gaussian | 2 | 100 | 100,000 | 0.039 | 0.034 |
| Gaussian | 5 | 100 | 100 | 0.009 | 0.042 |
| Gaussian | 5 | 100 | 1,000 | 0.002 | 0.007 |
| heavy | 2 | 100 | 1,000 | 0.107 | 0.097 |
| heavy | 2 | 100 | 10,000 | 0.078 | 0.058 |
| heavy | 2 | 20 | 1,000 | 0.035 | 0.020 |

The spec expects per-decision noise "hundreds of times the plausible Δ" (`spec_router_objective_v1.md` §8.7), i.e.
`σ/s₀` in the hundreds and `R` from about 10² to 10⁵ for tens to a hundred decisions: in that range two noise-only bins
put `w` at a bound in roughly 4–19% of runs, against the spec's own expectation that `w` "stays near 0.8 for the first
years". The collapse is transient (a third bin re-estimates `v̂`), but every decision served while two bins hold scores
draws its mix from that `w`. Gemini's description (1 df, missing `G/(G−1)`, Normal plug-in, slamming to 0.1 or 0.9) is
accurate. The code matches the spec's formula, so the fix (a `t_{G−1}` update or a prior on `v̂`) is a spec amendment.

### NEW-3: lesson gain in the rollouts (CONFIRMED; a documented placeholder)

In `router_objective/rollouts._Model.apply`, a `LESSON` action adds `self.theta.gamma * action.mass` to the topic's
latent ability (`believed`: the posterior mean of `γ` times the mass), or, on a diagnosed topic, the SG2 cause split at
the same mass, plus TE3a's learned deviation from the lesson curve's prior (`LessonCurve.deviation`). `theta.gamma` is a
draw of AD's practice increment `γ` (AD's per-graded-attempt learning step, prior `GAMMA_PRIOR = (0.2, 0.01)`, carried
through `router_objective/ad_link`). `action.mass` comes from `daily_plan/lesson_offer.check_mass`, read by
`action_inputs` as `record["mass"]["mean"]`: the posterior predictive mean of `σ(η₀ + u_L)` (confidence and prediction
terms at 0) from `learner/lesson_weight.replay_state`, i.e. the learned weight with which an in-lesson check enters the
mastery EKF, fitted on later cold outcomes through the mastery model's predicted success. So Gemini names both
quantities correctly, with one nuance: AD's `γ` is an observational estimate, not a causal one. Both
`check_mass`'s docstring ("RO4's placeholder, `γ` at it") and the rollouts docstring say this is the placeholder, and
practice actions are valued the same way (`γ` times their evidence mass). Design judgment, not a defect.

### NEW-4: FSRS departures (CONFIRMED in code; upstream comparison NOT CHECKED)

- `scheduling/fsrs.next_forget_stability` returns `max(value, S_MIN)` with no `min(·, S)` cap. Gemini's arithmetic
  checks: `next_forget_stability(5, 0.25, 0.1) = 0.3579`. On the real path `apply_review` updates difficulty first, so
  a lapse from D = 5 runs at D = 10 (0.3430). But R = 0.1 at S = 0.25 needs about 779,000 days under the default
  `w₂₀ = 0.1542`. Scanning starting stabilities {0.212, 0.5, 1.0, 1.2931, 2.0, 2.3065} at D = 5 and 10 and gaps of 1 to
  3,650 days (computed with `apply_review`): a lapse raises stability only from S = 0.212 (AGAIN's initial
  stability), first after 542 days (R = 0.299), and by an amount that rounds to zero at four decimals; no other start
  does within ten years. So a lapse can raise stability, but at default weights the case is practically unreachable. Fitted weights (`w₀`–`w₃`, `w₂₀` are fitted) could change reachability; not checked.
- `next_difficulty` applies `D − w₆(G − 3)`, then mean reversion with `w₇ = 0.001`; no `(10 − D)/9` damping. From
  D₀(GOOD) = 2.118, repeated AGAIN gives 8.150, then 10.0 (computed).
- `rating_from_score(1, 1)` is `EASY` (initial stability `w₃ = 8.2956` d against GOOD's 2.3065 d); `0/1` is `AGAIN`.
- Whether each departs from upstream: NOT CHECKED. The repo documents these as built and states that upstream was not
  compared (`docs/paper/sections/03_memory_and_scheduling.tex`, "As built: (1)…(5)").

### NEW-5 and Q1: the grader calibration channel, end to end (PARTLY)

1. **What writes `grader_calibration_models`.** `grader_calibration.seed_heuristic_priors` (one global prior per
   response schema at reliability `max(0.80, 0.92) = 0.92`, plus identity priors for the two probe policies, all
   `status = "heuristic"`, concentration 2.0), run on every resolution; `grade_resolution._persist_fallback_model` and
   `diagnosis/probe_robust._persist_pinned_channel` (persisted copies for foreign keys and replay); and
   `ops/calibration.import_calibration_bundle` (CLI `learnloop calibration import`), which writes externally supplied
   alphas as `simulation_validated`. No code fits a model from the learner's own data, and
   `grader_calibration.validate_promotion` (the `live_calibrated` guard) has no caller. No writer exists for the
   `grader_channel_prior` fitted-parameter scope either (`learnloop fit` writes `fsrs_weights` and `followup_gate`).
2. **The heuristic channel.** `heuristic_alphas` spreads `ν₀ = 2.0` over 3 observed classes × 4 confidence buckets
   (12 cells per true class) with the split 0.05/0.15/0.40/0.40. A model or self grade's identity hash
   (`grader_identity_hash(provider = grading_source, model_revision, …)`) matches an identity seed only if its
   provider/revision equal the seeds' (`"ai"`, `"diagnostic_microprobe_v1"` or `"diagnostic_longform_v1"`); otherwise
   only the global prior applies.
3. **The posterior and certainty.** With a uniform class prior and a `success` emission, `P(Z | E) = (0.92, 0.04, 0.04)`
   in every bucket (the split cancels), so `c₀ = 1 − H/ln 3 = 0.6958`. `certainty_lcb` returns `min(c₀, Q₀.₂₅ of 129
   members)` and equals `c₀` in essentially every seed (2-08). Persisted as `shared_certainty_lcb`.
4. **The mass.** `EffectiveObservation.effective_mass = m_type × min(1, c_LCB/c)`, and
   `canonical_projection.p0_effective_evidence_mass` returns `effective_mass × certainty`, i.e. `m_type × c_LCB` (its
   docstring says so on purpose: direction comes from the evidence ledger, so the aleatoric certainty moves into the
   authority term).
5. **The credit.** For a single-criterion item with one primary target, a clean cold full-marks first-surface attempt
   of type `independent_attempt` (`m_type = 1.0`) banks `pmass = 0.6958`, allocated whole to the primary target,
   `certification_credit = 0.6958`, capped by the group budget `= emass = 0.6958`. **One clean cold AI-graded attempt:
   0.696. One clean cold self-graded attempt: 0.696** (identical; the confidence tap only selects the bucket). A
   deterministic option-letter grade: 0.696 too (D5). Demonstrated needs `≥ DEMONSTRATED_CREDIT = 1.0`
   (`goals/certification.is_demonstrated_credit`): two distinct surface groups give 1.392; a second attempt on the same
   surface group adds `0.25 × 0.696` (0.870 total, as Gemini says), a third reaches 1.044. Only an adjudicated anchor
   (`grade_resolution.append_adjudication`, full trust → certainty 1) banks the full `m_type`.

So "credit capped at ≤ 0.696" and "≥ 2 surfaces needed" are confirmed; "a self-grade gets 1.0", "spurious bucket
noise" and "penalizes AI grades below self-grades" are wrong.

### G3-4: causal-probe episodes cannot move their posterior (PARTLY: true today under a condition)

The ledger row (`docs/reviews/refactor-bug-ledger.md`, G3-4, found 2026-11-20 by the G3 rerun on the owner's upgraded
vault, aggregates only) records that on all five causal-probe presentations measured, every locked hypothesis mapped to
the card's `other_or_unknown` row, selection information was 0, each posterior equalled the verbalized prior and the
four episodes completed as `action_equivalent`. Its status is "open; the owner's call", and the fix column says "none
yet".

The mechanism is in `diagnosis/probe_families.map_episode_labels_to_slots`: a label that is a card slot, or has a slot
alias, keeps its own row; `confuses_with:` labels map to `confuses_with_neighbor` when the card has that slot and its
binding matches; `misconception:` labels map to `holds_misconception` likewise; every other label (the causal template
hypotheses among them) falls to `other_or_unknown` when the card has it. When every locked label falls there, all
hypotheses share one likelihood row, so any outcome leaves the posterior unchanged (`probe_episodes._bayes_update`
normalizes identical factors) and expected information is 0.

**Today at mvp-0.87:** the function last changed on 2026-08-20 (`git log -L`), before the measurement; commits after 2026-11-20 touching the probe
modules (G2 fix rounds, `K9.17` at mvp-0.79 "released holds and regrades feed the probe episode's belief") change what
feeds the belief, not the slot mapping. G4 was closed on 2026-11-23 by the owner's decision not to unify the two
beliefs (`refactor-status.md`); that does not touch G3-4. So the claim is true for every presentation whose card binds
none of the episode's locked labels, which is what was observed on every measured presentation. It is not true by
construction for all episodes: a card that names the labels as slots or aliases, or binds the episode's confusable or
misconception, separates them. Gemini's "every locked hypothesis … for every live causal-probe episode" overstates
the scope; its consequences (EIG 0, posterior frozen at the prior) are right under the condition. Its add-on that the
router's `evaluate_probe` "falls back to the 5% probe coin" is not the mechanism: the probe coin (rate = the stop
coin's, `router_objective/probe_coin.share`) exists for probes the router cannot value before they are written.

### Five notions of ability, and the mastery EKF's consumers after mvp-0.71

The five exist: the per-LO mastery EKF (`learner/mastery.py`), the canonical facet×capability Beta ledger
(`substrate/canonical_projection.py`), the blueprint noisy-AND (`learner/blueprint_projection.py`), AD's explanatory
IRT (`adaptive_difficulty/`) and per-item FSRS (`scheduling/fsrs.py`). From `LABEL_RETIRED_ALGORITHM_VERSION = "mvp-0.71"`,
`mastery.item_irt_params` returns `(a, 0.0)` with `a = discrimination_default = 1.0`, and `LiveMasteryPredictor` stops
loading item parameter states. Consumers reading that `b = 0` filter today:

| Consumer | Function that reads it | What `b = 0` does there |
|---|---|---|
| Placement fast-track | `placement/predictor.active_predictor` → `LiveMasteryPredictor.predict_item`; `placement/rules.fast_track_verdict` | `P(θ_L > logit 0.75) ≥ 0.8` on the LO's posterior alone |
| Placement check-item choice | `placement/state.choose_check_items` (and the second picker at L1485) ranking by `predict_item(...).p_success` | every unseen item on an LO has the same `p`; order falls to item id |
| Quick check | `diagnosis/quick_check` → `LiveMasteryPredictor.conditional_gain` | gain depends only on (μ_L, V_L) (`h = a·p(1−p)`, `a = 1`) |
| Delayed-check pitching | `delayed_checks.predicted_item_success` → `pick_with_receipt` (nearest `practice_band` midpoint 0.75) | all items on an LO tie; a seeded uniform draw with propensity 1/n |
| Bayesian surprise | `attempts/surprise.py` (the mastery update's KL; the predictive surprise reads AD's forecast from the same tag) | KL of the `b = 0` update (with the undrifted prior variance, VERIFY #19) |
| Lesson weight | `learner/lesson_weight` (`trajectory_success`, `predicted_success`, `pool_implied_mass`, `_update_source_offset`) | the check mass and δ_gen are fitted against the `b = 0` EKF's predictions |
| Scheduler reward | `scheduling/selection_rewards._predicted_correctness`, `predicted_facet_recall`, `predicted_correctness_from_vectors` | LO mastery backbone with `difficulty_b = 0` |
| Learned tail features | `router_objective/learned_tail` (`mastery_p`, `mastery_var` from RO0's mastery snapshot, `tail_data.snapshot_mastery`) | state features read the EKF |
| Knowledge-well display | not traced (frontend) | NOT CHECKED |

So Gemini's list (placement fast-tracking, quick checks, delayed-check pitching, surprise, `lesson_weight`) is confirmed
consumer by consumer; whether migrating them is right is an owner decision (Q2).

### The other named items

| Claim | Verdict | Code |
|---|---|---|
| AD prediction omits drift at prediction time | CONFIRMED | `adaptive_difficulty/state.View.prediction` is `bank.moments(projection)`; `model.Bank.drift` (variance only, `DRIFT_PER_DAY = 0.01`, no mean change) is called only from `View.observe` and `observe_points` |
| Coupling default off | CONFIRMED | `adaptive_difficulty.learned_coupling = false`; `priors.hyper_grid` is 3 splits × 4 couplings × 3 implications = 36, of which 3 are uncoupled |
| `adaptive_difficulty/memory.py` unused | CONFIRMED | its docstring: "An unused, value-only FSRS fold"; no importer in `src/` outside `sim/` |
| Canonical Beta beliefs never decay | CONFIRMED | `project_canonical_facet_state` adds masses with no time term; `certification_credit` only accrues positive credit |
| `EffectSlope` n = 0, unfitted | CONFIRMED | constructed from config priors in `daily_plan/objective_chooser` each decision; `types.EffectSlope.version = "effect_slope_v1:prior"`; no fitter in `src/` |
| Rollout K depends on LLM latency | CONFIRMED | `rollouts._evaluate` doubles the draws (8 → 64) while `keep_going()` holds; `daily_plan/objective_job` passes `keep_going = LLM event not set and before the deadline` |
| `stop_coin.handed_over` freezes κ₀'s prior centre at the first response | CONFIRMED | the seed in force at the first randomized offer with a response becomes the prior's centre for good (`log κ₀ ~ N(log κ_s, 0.7²)`); the posterior keeps updating; documented |
| `partial` reveals silently dropped | PARTLY | `serve_eligibility.resolve_verdicts` / `verdicts_given`: only a criterion judged `"true"`, `gave_away`, or a stated key of ≥ 12 characters moves anything; documented (owner ruling), and the verdict is stored and quotable |
| Most logged propensities are never consumed | PARTLY | Consumed: the router mix's `μ` (`weight.score`), the stop coin (`stop_coin` return-slope contrasts; `learned_tail.coin_contrasts`), the dose offers (`dose_report.offer_effect`), Reader cue holdouts (`reader/reader_report._holdout_estimate`, self-normalized IPS), lesson-suggestion arms (`router/suggestion_report`, `1/propensity`), FG1's floor (`router_objective/calibration_report`, IPS-weighted, labelled exploratory). No estimator found for: `ad_selections.propensity` / `pair_propensity`, the hint chooser's joint propensity, the scheduler's seeded queue exploration, the delayed-check tie draw (1/n), the vault-or-generated draw (0.5/1.0; `lesson_weight._update_source_offset` pools both), the prefetch draw, the workbench passage draw, the open picks |

## Claims by section

Verdicts: CONFIRMED, WRONG, PARTLY (which part), NOT CHECKED (why). File paths are under `src/learnloop/` unless
given otherwise.

### X. Executive summary and verdict table

| Id | Claim | Verdict | Evidence |
|---|---|---|---|
| X-01 | Five partially overlapping notions of ability/recall exist | CONFIRMED | see "Five notions"; "no coherent scale" is a judgment |
| X-02 | mvp-0.71 retired item difficulty (b = 0) from the mastery EKF | CONFIRMED | `learner/mastery.item_irt_params`; `algorithm_versions.LABEL_RETIRED_ALGORITHM_VERSION = "mvp-0.71"` |
| X-03 | Several flagship models run permanently on heuristic priors or dead branches | PARTLY | grader channel importable, gate weights fittable; the rest as stated |
| X-04 | Most logged propensities are never consumed by any estimator | PARTLY | see "The other named items" |
| X-05 | C1: FSRS-6 departures are undocumented (no damping, HARD cap, dead w17–19, non-FSRS clock advance) | PARTLY | all four confirmed in code; documented in the paper's §3 and `scheduling/fsrs_fitting.py` |
| X-06 | C1: sloppy fitter filtering | CONFIRMED | 1-15 |
| X-07 | C2: permanently unfitted 12-cell channel, ν₀ = 2.0, r ≥ 0.92 | PARTLY | 2-03, 2-04 |
| X-08 | C2: AI-graded credit capped at ≤ 0.696 | PARTLY | cap confirmed; it applies to every non-adjudicated grade |
| X-09 | C2: spurious confidence-bucket noise | WRONG | 2-08 |
| X-10 | C2: uncalibrated Decider outputs; silent dropping of `partial` reveals | PARTLY | uncalibrated confirmed (2-10); dropping documented, verdict kept (2-11) |
| X-11 | C3: b = 0 EKF drives downstream decisions; zero-decay Beta; difficulty-blind noisy-AND | CONFIRMED | consumer table; 3-07; 3-12 |
| X-12 | C4: omitted drift in `View.prediction`, coupling off (3 points), `CENSORED` rule, `offer_effect` defect | CONFIRMED | 4-01, 4-09, 4-02, NEW-1 |
| X-13 | C5: 1-df two-bin weight update, κ₀ hand-over, prior-only EffectSlope, latency-dependent K, EKF mass × γ | CONFIRMED | NEW-2, 5-13, 5-07, 5-09, NEW-3 |
| X-14 | C6: EVSI rejects verbalized priors, minutes-only default loss, 60 min/nat fallback, linear tempering, held grades in `misconception_posterior` | CONFIRMED | 6-04, 6-07, 6-06, 6-03, 6-12 (G3-4 itself: 6-01) |
| X-15 | C7: TE6 50/50 draw with δ_gen; lesson weight calibrates the EKF; the router uses its mass as a gain multiplier; placement and pitching on the EKF | CONFIRMED | 7-01, 7-02, NEW-3, 7-08–7-11 |
| X-16 | C8: Thompson prefetch; hints sample uncalibrated Decider probabilities with no feedback loop; BM25 + RRF live, embeddings and learned fusion off | CONFIRMED | 8-01–8-09 |
| X-17 | Action 1: `monitoring.confidence_sequence` tunes ρ from the data | CONFIRMED | VERIFY #8 (known) |

### 1. Memory and scheduling

| Id | Claim | Verdict | Evidence |
|---|---|---|---|
| 1-01 | `FSRS6_DEFAULT_WEIGHTS` copied verbatim from py-fsrs v6.3.1 (fsrs.py:22–44) | NOT CHECKED | the comment names the release and commit and the lines match; verbatim-ness needs upstream |
| 1-02 | w17–w19 dead, no same-day branch | CONFIRMED | no formula in `scheduling/fsrs.py` reads indices 17–19; `fsrs_fitting.py` docstring |
| 1-03 | A review minutes later runs the long-term formula, R ≈ 1, almost no stability change | CONFIRMED | `next_recall_stability`: `exp((1−R)·w₁₀) − 1 → 0` as R → 1; upstream's short-term formula NOT CHECKED |
| 1-04 | `next_difficulty` has no linear damping; w₆ = 3.0194, w₇ = 0.001 | CONFIRMED | `next_difficulty`; "weights trained with damping" NOT CHECKED |
| 1-05 | Post-update D feeds the stability updates | CONFIRMED | `apply_review`; upstream convention NOT CHECKED |
| 1-06 | HARD capped at S_{t−1}; HARD is ρ ∈ [0.25, 0.60); w₁₅ = 0.6014 | CONFIRMED | `next_recall_stability`, `rating_from_score` |
| 1-07 | No lapse cap, so a lapse can raise stability (0.358 > 0.25 at D = 5, R = 0.1) | PARTLY | mechanism and arithmetic confirmed; the example needs ~779,000 days; see NEW-4 |
| 1-08 | `family_memory` shadow model is unread | CONFIRMED | `family_memory_state` has no reader outside its rebuild; `field/memory.py` never reads the store |
| 1-09 | Cuts (0.25, 0.60, 0.90); a 1-point item reaches only AGAIN/EASY; w₃ = 8.2956; easy bonus w₁₆ = 1.8729 | CONFIRMED | `rating_from_score`, `initial_stability` |
| 1-10 | Non-FSRS answered attempts skip the (D, S) update but advance `last_attempt_at` | CONFIRMED | `attempts/attempts._fsrs_review` ("Working the item restarts elapsed time via last_attempt_at"), except variant requests (`grade_application`) |
| 1-11 | Surprise is a Gaussian NLL `½(z² + ln 2πV)` | CONFIRMED | `attempts/surprise.py` (predictive_surprise) |
| 1-12 | Predictive surprise from AD's forecast, Bayesian surprise from the EKF with undrifted prior | CONFIRMED | `surprise.py` docstring and body; VERIFY #19 (known); the "mvp-0.71–0.76" range not traced |
| 1-13 | `estimate_ability_transition`: `0.04 + 0.04(1 − y)` vs `0.02·y` | CONFIRMED | `attempts/ability_transition.estimate_ability_transition` |
| 1-14 | Fit of 8 indices (0,1,2,3,8,9,10,20), `min_reviews = 50` over all non-initial reviews ≥ 0.5 d, L2 λ = 1.0 | CONFIRMED | `fsrs_fitting.FIT_INDICES`, `fit_fsrs_weights`, `review_log_loss`; `fitting.fsrs.*` defaults |
| 1-15 | `review_log_from_attempts` filters only held grades; includes primed, diagnostic and variant-request attempts | CONFIRMED | `scheduling/review_log.review_log_from_attempts` (`applies_review = id not in held`); defect D3 |
| 1-16 | Fitted weights apply retroactively on replay without rebuilding stored `due_at` | NOT CHECKED | not traced |
| 1-17 | Gate on in-sample relative improvement ≥ 0.01, no holdout | CONFIRMED | `fit_fsrs_weights` (`improved = relative_improvement >= min_relative_improvement`, same log) |
| 1-18 | `facet_weakness` (0.20) and `targeted_boundary_fit` (0.15) both reward weak facets | CONFIRMED | `selection_rewards` practice reward (repair weights boundary fit 0.10) |
| 1-19 | `forgetting_risk` in both `P_legacy` and `R_OTHER` | PARTLY | in the practice reward (0.20) and the scheduler's priority (`forgetting_risk_weight`, scheduler.py ~L3039); labels are the assessment's |
| 1-20 | Exploration 0.10, window 0.15; no consumer of queue propensities; exploration disabled under the router | PARTLY | values and no-consumer confirmed; disabled only for the staged plan pool (`daily_plan/engine` session builder), not for Today's full list or CLI/TUI queues |
| 1-21 | `new_item_reviews_14d = 4` assumed per new item | CONFIRMED | `daily_plan/admission.py` cost rule |
| 1-22 | Scheduler weights 1.0 / 0.25 / 0.5 / 0.25 | CONFIRMED | effective_defaults.toml 1034–1040 |
| 1-23 | PRACTICE band [0.55, 0.75]; overload 0.25/0.45/0.55; scaffold 0.12; retrieval 0.15; bad item 0.10 | CONFIRMED | `_gradient_fit`, `_overload_penalty`, `predicted_correctness_from_vectors` |
| 1-24 | `exp(−Δt/7)` in surprise, scheduler and probes | CONFIRMED | surprise.py ~L217, scheduler.py ~L4363, diagnosis/probes.py ~L1437 |
| 1-25 | Plan constants 0.8, 14, 4, 120, 15.0 | CONFIRMED | effective_defaults.toml 707–717 |
| 1-26 | `BACKOFF_SCHEDULE_DAYS = (1, 3, 7)` | CONFIRMED | `daily_plan/adherence/deferrals.py` |
| 1-27 | `anchors_from_attempts` avoids `last_attempt_at` but does not filter variant requests | CONFIRMED | `scheduling/intent/recall_targets.anchors_from_attempts`; defect D4 |
| 1-28 | `forgetting_risk` reads `last_attempt_at`; the due gate reads the intent's effective due | CONFIRMED | `scheduling/scheduler._forgetting_risk` |
| 1-29 | The chooser picks among staged's top k = 6; staged order sets the support, tie-break and fallback | CONFIRMED | `router.k = 6`; `daily_plan/engine` docstring (planner rank is the tie-break); VERIFY A.1 #16 |
| 1-30 | mvp-0.46 removed the surprise interval factor; RE2 single retrievability | CONFIRMED | `scheduler.surprise.remove_interval_factor = true` (kill switch at mvp-0.46); `fsrs.retrievability` docstring |

### 2. Evidence, grading channel, reveal adjudication

| Id | Claim | Verdict | Evidence |
|---|---|---|---|
| 2-01 | `assessed_rubric_score` rescales assessed criteria and keeps fatal-error caps | CONFIRMED | `attempts/attempts.assessed_rubric_score` |
| 2-02 | `coldness_receipt_v5` declares 8 unobserved channels | CONFIRMED | `attempts/coldness_receipt.KNOWN_UNOBSERVED_CHANNELS` (8 names) |
| 2-03 | No fitter writes fitted rows to `grader_calibration_models` | PARTLY | no fit from learner data; external import exists; see NEW-5 item 1 |
| 2-04 | ν₀ = 2.0, r = max(r_policy, 0.92) = 0.92, split 0.05/0.15/0.40/0.40 | CONFIRMED | `grader_calibration.PRIOR_CONCENTRATION`, `CONFIDENCE_MASS_SPLIT`, `seed_heuristic_priors` |
| 2-05 | The split cancels; c₀ ≈ 0.696 in every bucket | CONFIRMED | computed: 0.6958 for all four buckets |
| 2-06 | Diagonal / off-diagonal alphas 0.092 / 0.004 (unknown) and 0.736 / 0.032 (high) | CONFIRMED | `heuristic_alphas` arithmetic |
| 2-07 | `certainty_lcb` draws 128 Dirichlet vectors of 12 cells | CONFIRMED | `diagnosis/robust_composition.certainty_lcb`, `ROBUST_DRAW_COUNT = 128` (one per true class per draw) |
| 2-08 | The 25th-percentile LCB varies dramatically by bucket | WRONG | equals c₀ in essentially all seeds (Summary) |
| 2-09 | P(Z given E) assumes a uniform class prior | CONFIRMED | `posterior_over_true_class`, `certainty_lcb` (prior None → uniform) |
| 2-10 | Decider: no calibration claim; strict argmax, ties are no answer; quotes verified as substrings | CONFIRMED | `ai/decisions.py` docstring; `attempts/reveal_judgment.py` |
| 2-11 | `partial` verdicts move nothing unless the key (≥ 12 chars) is stated | PARTLY | rule confirmed (`serve_eligibility.resolve_verdicts`, `verdicts_given`); documented, verdict kept |
| 2-12 | A short key slips through while a verdict is pending (VERIFY #16) | PARTLY | real, and a recorded decision (`algorithm-mvp-0.86.md`, RA-V-3); VERIFY #16 is the token list/set item |
| 2-13 | `AUTO_PRIME_REVEAL_THRESHOLD = 0.35`, a binary primed flag | CONFIRMED | `serve_eligibility.py`; the receipt's zero-row rule not traced |
| 2-14 | `effective_observation` strips aleatoric certainty, `canonical_projection.py:205` multiplies it back: `m_P0 = m_type·c_LCB` | CONFIRMED | `p0_effective_evidence_mass`; deliberate per its docstring (ruling A) |
| 2-15 | A self-graded or deterministic 100% attempt gets m_P0 = 1.0, certifies in one | WRONG | Summary |
| 2-16 | AI-graded ≤ 0.696; two attempts on one surface group 0.870 < 1 | CONFIRMED | NEW-5 item 5 (a third reaches 1.044) |
| 2-17 | `calibration_streams` base 0.05 and three 5× oversamplings; adjudication tier 4; nothing updates the channel online | CONFIRMED | `attempts/calibration_streams.py`; `grade_resolution.ADJUDICATION_GRADER_TIER` |
| 2-18 | Floor 0.92 and LCB quantile 0.25 | CONFIRMED | `params/fitted_params.py` |
| 2-19 | 25 h display coverage; `EPISODE_REVEAL_BUDGET = 0.85` in `coldness_receipt.py` | PARTLY | values confirmed; the budget is in `diagnosis/remediation.py` |
| 2-20 | Attempt-type masses 1.0/0.8/0.7/0.5/0.35/0.3/0.0 and coverage 0.85/0.80/0.75/0.65/0.45/0.25 | CONFIRMED | effective_defaults.toml 440–479 |
| 2-21 | `BOUNDED_TRUST_WEIGHT_DEFAULT = 0.5` | CONFIRMED | `attempts/grade_resolution.py` |
| 2-22 | Twelve partly unified definitions of assisted/cold, with the cited examples | PARTLY | the examples are confirmed (0.35 total, AD's hint-after-work at y ≥ 0.8 → category 1, bound primed → `CENSORED`); the count of twelve not checked |
| 2-23 | Twelve secondary readers still read raw `reveal_events` | CONFIRMED | `algorithm-mvp-0.86.md`, "Left reading the count" |
| 2-24 | Self-grades bypass the channel discount (c₀ = 1.0) | WRONG | Summary |
| 2-25 | Figures fold into `help_assists` at level 2 | CONFIRMED | `figures/help.FIGURE_LEVEL = 2` |
| 2-26 | The channel inflates certification cost about 1.4× | CONFIRMED | 1/0.6958 = 1.44, for every non-adjudicated grade |

### 3. Mastery, facet beliefs, certification

| Id | Claim | Verdict | Evidence |
|---|---|---|---|
| 3-01 | b ≡ 0, a ≡ 1 (mastery.py:854–855); `priming_b_offset = 2.0` | CONFIRMED | `item_irt_params`; defaults |
| 3-02 | `R_y = σ²p(1−p)/max(w, 0.10) + σ²_interp` | CONFIRMED | `mastery.py` ~L921; σ²_interp only for `ai`/`codex` grades (`attempts._interpretation_variance`) |
| 3-03 | `γ_sharp ∈ [1, 3]` raises w only on an error | CONFIRMED | `learner/recall_coverage.resolve_error_impact`; gains 0.35/0.8/1.5 |
| 3-04 | Step cap 4.0, abs(μ) ≤ 5.0 (mastery.py:1051–1056); variance ignores the clamp | CONFIRMED | `_ekf_update_mastery` |
| 3-05 | Variance floor `max(P, 0.5(1 − c))` | NOT CHECKED | constants confirmed (0.5 at zero coverage, 0.0 at full); function not re-read |
| 3-06 | Claims move μ only; tutor-gap pseudo-count fixed at 2.0 | CONFIRMED | `mastery.apply_claim_evidence` (variance `max(merged, current)`); `tutor_promotion.gap_claim_pseudo_count = 2.0` |
| 3-07 | Canonical (α, β) and certification credit never decay | CONFIRMED | `project_canonical_facet_state` |
| 3-08 | The delayed cold probe at day 14 checks once; Demonstrated permanent unless withdrawn | PARTLY | horizon 14, window 7 (`goals/certification_cold_probe.COLD_PROBE_POLICY_DEFAULTS`); credit never decreases; withdrawal not traced |
| 3-09 | 3 passes + 1 failure → α ≈ 3.1, β ≈ 1.7 | CONFIRMED | arithmetic with Beta(1, 1) and ~0.7 mass each on distinct surfaces |
| 3-10 | Success split by `ROLE_WEIGHTS` (1.0/0.3), failure by attribution only; 0.625 dilution | CONFIRMED | `learner/capability_mapping.allocate_success_mass`; the canonical failure loop; dilution only for exercised supporting targets |
| 3-11 | AD4 levels not built; `DEMONSTRATED_CREDIT = 1.0` | CONFIRMED | `goals/certification.py`; `adaptive_difficulty/readiness.py` ("Demonstrated level / K is AD4's") |
| 3-12 | Blueprint slip 0.05, guess 0.25 (MC) / 0.0 (CR) | CONFIRMED | defaults 464–466 |
| 3-13 | Two-point IRT (±2, cuts ±1); question ratio fallback 0.45/0.35, switch at N ≥ 12 | CONFIRMED | `probe.irt.*`; `tutor/question_signal`, both `min_samples = 12` |
| 3-14 | Facet recall blend `n_prior = min(4.0, n_mastery)` | CONFIRMED | `selection_rewards.predicted_facet_recall` |
| 3-15 | The same attempts update μ_L and (α_f, β_f) | CONFIRMED | both fold the attempt ledger |
| 3-16 | `d_fam` over W = 8 vs `d_rep = 0.25` | CONFIRMED | `familiarity_recent_attempt_window = 8`; `DEFAULT_REPEAT_SURFACE_DISCOUNT` |
| 3-17 | Horizon ratio 1.0 for a facet with no FSRS-reviewed items | CONFIRMED | `goals/goal_projection._retention_ratio` (documented, flag returned) |
| 3-18 | Exam variance `Σ w²p(1−p)/n` ignores uncertainty in p; unmeasured facets read 0.0; VERIFY #12–#13 | PARTLY | variance and known items confirmed (`goals/exam_readiness`); unmeasured → 0.0 not traced |
| 3-19 | Mastery constants 3.0, 0.01, 4.0, 2.0, 1.0 | CONFIRMED | defaults 646–668 |
| 3-20 | Recall-coverage constants (0.5, 4.0, 8, 0.5/0.7/0.85, 3.0, 0.5) | CONFIRMED | defaults 840–914 |
| 3-21 | `FAILURE_THRESHOLD = 0.40` | CONFIRMED | `substrate/canonical_projection.py` |
| 3-22 | `max_embedded_credit_share = 0.5`, `max_groups_per_attempt = 3` | CONFIRMED | defaults 468–469 |
| 3-23 | Question ratios 0.45 / 0.35; uncertainty mass 0.15 | CONFIRMED | defaults 1113, 1127, 1130 |
| 3-24a–g | The EKF still feeds (a) the scheduler reward, (b) placement, (c) quick checks, (d) lesson weight, (e) delayed pitching, (f) surprise, (g) the learned tail | CONFIRMED | consumer table (7 rows, counted once each) |
| 3-24h | … and (h) the knowledge-well display | NOT CHECKED | frontend |
| 3-25 | Capability aggregation differs (fold vs max) | CONFIRMED | VERIFY #13 (known) |

(3-24a–g count as seven CONFIRMED rows in the totals.)

### 4. Adaptive difficulty

| Id | Claim | Verdict | Evidence |
|---|---|---|---|
| 4-01 | `View.prediction` never drifts; variance grows 0.01/day only at an observation; no mean decay | CONFIRMED | see "The other named items" |
| 4-02 | `CENSORED` for a bound primed attempt or y ≥ 0.8 with unknown help timing; likelihood P(Y ≤ 1); pre-exposed and unbound primed excluded | CONFIRMED | `adaptive_difficulty/outcomes.category`; `model.category_likelihood` |
| 4-03 | Only the first graded attempt per surface group updates (D10) | CONFIRMED | `outcomes.eligibility` (`repeat_surface`) |
| 4-04 | `adaptive_difficulty/memory.py` is unused | CONFIRMED | its docstring; no importer |
| 4-05 | τ₀ = 1.0, κ = 1.5, λ = 0.02 (and a = 1.0) | PARTLY | the three constants confirmed (`priors.py`); a = 1.0 not traced |
| 4-06 | Reading and lesson windows reset on any graded attempt | CONFIRMED | `state.View.close_windows` |
| 4-07 | 18 feature weights, prior variance 0.09, means ±0.5 | PARTLY | 18 rows, variance 0.09 (0.16 for two); means range −0.7 to 0.6; other parameter counts not checked |
| 4-08 | Report computes feature–time correlation, aliased coordinates (< 5%) and ±1 SD sensitivity | CONFIRMED | `adaptive_difficulty/report.py` (`ALIASED_SHARE = 0.05`, `_sensitivity`) |
| 4-09 | `learned_coupling = false`; the 36-point grid collapses to 3 | CONFIRMED | defaults line 16; `priors.hyper_grid` |
| 4-10 | `offer_effect` conditions ranges on the realized arm (L185–192) | CONFIRMED | NEW-1 |
| 4-11 | `offer_effect` drops rows with no outcome | CONFIRMED | the `row.outcome is None` filter |
| 4-12 | `ad_selections` logs `propensity` and `pair_propensity` (serving.py:269); nothing reads them | CONFIRMED | `adaptive_difficulty/serving.py`; no estimator found |
| 4-13 | `ad_dose_offers` propensities are read by `offer_effect` | CONFIRMED | `report._dose_offers` → `OfferOutcome` |
| 4-14 | The observational reading curves are confounded by struggle, as `dose_report` says | CONFIRMED | `dose_report` module docstring |
| 4-15 | `ad_state` stores marginals; serving replays the stream | NOT CHECKED | not traced |
| 4-16 | `COLD_START_VARIANCE` 3.0, `WARMTH_HOURS` 6.0, `DRIFT_PER_DAY` 0.01, `DOSE_SCALES` (1, 4), `GAMMA_PRIOR` (0.2, 0.01), `ZETA_PRIOR` (1.0, 0.25) | CONFIRMED | `adaptive_difficulty/priors.py` |
| 4-17 | AD defaults (bands, overlap 0.1, margin 0.05, calibrate 0.25, floor 0.1, 3 offers) | CONFIRMED | defaults 4–29 |
| 4-18 | `CS_N0 = 200`, `BAND_MISSED = (0.60, 0.88)`, after 200 | CONFIRMED | `adaptive_difficulty/monitoring.py` |
| 4-19 | Surprise's predictive part reads AD's p | CONFIRMED | `attempts/surprise.py` |
| 4-20 | Rollouts combine AD's η with FSRS's R through a logistic combiner | CONFIRMED | `router_objective/rollouts`, `memory.Combiner` |

### 5. Router objective and policy

| Id | Claim | Verdict | Evidence |
|---|---|---|---|
| 5-01 | Cutoff `C = max(90, max t_u)` | CONFIRMED | `router_objective/types.py` (~L254) |
| 5-02 | A lesson adds `γ·mass` (+ TE3a deviation) | CONFIRMED | NEW-3 |
| 5-03 | Topic-level median (S, D); vectorized FSRS GOOD/AGAIN in rollouts | CONFIRMED | `daily_plan/objective_inputs` (medians); `rollouts` (`fsrs.review(..., good)`) |
| 5-04 | Single LO, scalar mass, `DURATION_LOG_SD = 0.7` | CONFIRMED | `lesson_offer.action_inputs`, `duration_model` (0.7 is the known within-lesson spread; the median is learned) |
| 5-05 | Luce likelihood with G at the decision's κ₀; endogenous offers included; no availability covariate | CONFIRMED | `stop_coin` docstring, `offers`, `_gain` (all documented) |
| 5-06 | Anderson–Rubin return slope; integer-day ceiling | CONFIRMED | `stop_coin.fit_return_slope`; `rollouts` L339, L843; "frequently False" not checked; live b held at 0 until identified (VERIFY A.1 #19) |
| 5-07 | EffectSlope never fitted, priors N(0, 0.04), N(0.2, 0.04) | CONFIRMED | see "The other named items" |
| 5-08 | The correction adds `α + β·(probability difference)` on the logit | CONFIRMED | `rollouts._effect_correction`, `apply` (the documented §8.4 form) |
| 5-09 | K doubles 8 → 64 while the LLM call is out | CONFIRMED | `rollouts._evaluate`; `daily_plan/objective_job` |
| 5-10 | `posterior` activates at two bins; `v̂ = n⁻²Σg_b²` without G/(G−1); Normal plug-in | CONFIRMED | NEW-2 |
| 5-11 | The IPS multiplier reaches 10²–10³; s₀ = 0.01 | CONFIRMED | `1/(μ·r)` with μ ≥ 0.02, `r_L = 1/N_d` (`router_objective/checks.py`); `delta_prior_sd = 0.01` |
| 5-12 | The completion rate is pooled, not conditioned on the action | CONFIRMED | `router_objective/scores.py` docstring |
| 5-13 | κ₀ hands over at the first responded randomized offer, prior `N(ln κ_s, 0.7²)` | CONFIRMED | `stop_coin.handed_over` |
| 5-14 | Stop-acceptance counting mismatch | CONFIRMED | VERIFY #11 (known) |
| 5-15 | FQE solves `(Zᵀ(Z − Z′) + λI)θ = Zᵀb` (learned_tail.py:330–342) | CONFIRMED | `learned_tail.fit` |
| 5-16 | The tail refits per generator version | CONFIRMED | `learned_tail.Fit.generator` |
| 5-17 | A forced draw with no return sets ŵ = 0 | CONFIRMED | `learned_tail.coin_contrasts` (unidentified → no contrast) |
| 5-18 | The combiner pools natural outcomes unweighted; `np.diag(covariance)` (memory.py:259) | CONFIRMED | `combiner_data` docstring; `memory.fit_combiner` |
| 5-19 | SG2 fits on self-selected rows, labelled so | CONFIRMED | `router_objective/miss_cause.SELF_SELECTED` |
| 5-20 | `V_pref` rescaled by `sd(Q̄)/sd(p)`; `w_pref` starts at 0 | PARTLY | scale match confirmed; 0 because unfitted unless the learned tail is on (`preferences.py`) |
| 5-21 | Router defaults (k, ε, horizon, densities, window, gap, shares, prior sd, coins, picks, effect slope) | CONFIRMED | defaults 931–1001 |
| 5-22 | `stop_coin` also sets the probe coin | CONFIRMED | `router_objective/probe_coin.share` (owner decision 2026-11-23) |
| 5-23 | Combiner priors (0, 1, 0.5) / (0.25, 0.25, 0.25) | CONFIRMED | `router_objective/memory.py` |
| 5-24 | `S = 0.75 R_cold + 0.25 R_next` | CONFIRMED | `router/outcomes.py` |
| 5-25 | The runaway guard only logs | CONFIRMED | VERIFY #10 (known) |
| 5-26 | "At least nine" nested sub-models | NOT CHECKED | a framing count |

### 6. Diagnosis, probes, value of information

| Id | Claim | Verdict | Evidence |
|---|---|---|---|
| 6-01 | G3-4: every locked hypothesis maps to `other_or_unknown`, EIG 0, posterior frozen | PARTLY | true when no card binds the labels; see G3-4 |
| 6-02 | This caps G2: `evaluate_probe` sees zero gain and falls back to the 5% coin | PARTLY | the ledger says G3-4 bounds G2; the coin is not a fallback for zero gain |
| 6-03 | `_bayes_update` mixes `wL + (1 − w)m`; order-dependent; w = 0.3 when contaminated | CONFIRMED | `diagnosis/probe_episodes._bayes_update`; computed: two observations in opposite orders give different posteriors at w = 0.3 and 0.5 and the same at w = 1 |
| 6-04 | EVSI admits only `support_weighted` priors, mislabelled (evsi.py:385–390) | CONFIRMED | `scheduling/evsi.LIVE_VALUE_PRIOR_BASES`; VERIFY #22 (known) |
| 6-05 | Most fresh post-miss diagnoses use the verbalized prior, so EVSI systematically abstains | NOT CHECKED | empirical |
| 6-06 | The fallback values a nat at 60 minutes | CONFIRMED | `diagnosis/voi_stopping` docstring; `voi_forecasting` |
| 6-07 | `measured_loss_enabled = false`; loss `m(a) + m(e)`, 3 + 3 min | CONFIRMED | default 481; `scheduling/action_loss.DEFAULT_INTERVENTION_MINUTES = 3.0` |
| 6-08 | Measured regime `0.151 × 6.0 × per-repeat minutes`, shrunk with k = 5 | CONFIRMED | `scheduling/unresolved_cost`; `evsi.unresolved_cost_prior_pseudo_count = 5.0` |
| 6-09 | Censoring biases the personal mean upward (only zero-repeat classes under 14 d censored) | CONFIRMED | `unresolved_cost` (`CENSOR_DAYS = 14.0`, censor only when no repeats) |
| 6-10 | `VALUE_PER_NAT_MINUTES = 60.0` (robust_composition.py:55) | CONFIRMED | |
| 6-11 | Two valuation engines: router-owned episodes vs EVSI / 60 min/nat sites | PARTLY | both live (`router_objective/diagnostic_value.evaluate_probe`; `voi_stopping` sites on by default); routing by episode kind not traced |
| 6-12 | Misconception odds; `sim_gate_trials = 8`; held grades not skipped | CONFIRMED | defaults 674; VERIFY #15 (known) |
| 6-13 | Gate weights 6/3, bias −11, steepness 12; live on hand-set weights | PARTLY | `diagnosis/gate_score.DEFAULT_GATE_WEIGHTS` (five 6.0, two 3.0); a `learnloop fit` set (scope `followup_gate`) is read live |
| 6-14 | Perturbation Dir(40·p + 1e-9), 129 members, agreement 0.90, ±0.15 | CONFIRMED | `robust_composition.py`; `evsi.PERTURBATION_DELTA` |
| 6-15 | ν₀ = 2.0 draws make the ensemble wide and abstentions frequent | NOT CHECKED | rate needs data; note: draws are near point masses and lead with a non-observed class in 5–8% of draws (computed) |
| 6-16 | Admission TV ≥ 0.25 on uncomposed rows; longform r = 0.80 | CONFIRMED | `probe_families.run_family_admission_gate`; VERIFY #22 (known) |
| 6-17 | Shrinkage 25.0, conditional 8.0, ordinal 0.60/0.25/0.10/0.04/0.01; FG1 probes single-use | CONFIRMED | `config/schema.py`, `probe_families.py`; `diagnosis/probe_instance_generation._register_single_use` |
| 6-18 | No live loop checks episode posteriors against delayed outcomes | NOT CHECKED | absence across the tree |
| 6-19 | `ROBUST_QUANTILE = 0.10`, `voi_stopping.robust_quantile = 0.25` | CONFIRMED | |
| 6-20 | Episode constants 0.85 / 0.30 / 0.1 / 0.35 / 0.3 / 4 | CONFIRMED | defaults 749–762 |
| 6-21 | IRT constants; `BRIDGE_SENSITIVITY 0.6`, `BRIDGE_SPECIFICITY 0.9` | CONFIRMED | defaults 780–786; `diagnosis/probes.py` |
| 6-22 | Misconception constants 0.15 / 3 / 0.85 | CONFIRMED | defaults 669–675 |
| 6-23 | `ESCALATION_RECURRENCE_K = 3`, TTL 30 d, 0.151, 6.0 | CONFIRMED | `diagnosis/causal_factor_deferral.py`; `unresolved_cost.py` |
| 6-24 | Gate weights (6,6,6,6,6,3,3) | CONFIRMED | `gate_score.DEFAULT_GATE_WEIGHTS` |
| 6-25 | Cold-start hypothesis priors from `sigmoid(μ_L)` with 0.3/0.25/0.35 | CONFIRMED | `diagnosis/probe_hypotheses.py` |
| 6-26 | Two grader matrices: symmetric 0.90/0.80 and the channel at ≥ 0.92 | CONFIRMED | `probe_families.GRADER_CHANNEL_RELIABILITY`; `grader_calibration.seed_heuristic_priors` |

### 7. Lesson weight, delayed checks, placement

| Id | Claim | Verdict | Evidence |
|---|---|---|---|
| 7-01 | τ ∈ {0.1, 0.2, 0.4}; 21-point λ grid, Beta(1, 4); 81-point δ_gen grid, N(0, 0.5²) | CONFIRMED | `learner/lesson_weight.py` constants |
| 7-02 | The lesson weight calibrates the mastery EKF's predictions | CONFIRMED | module docstring; `trajectory_state` |
| 7-03 | `pool_implied_mass`: 60-step bisection on ±12, the nearer end when out of reach (L891–928) | CONFIRMED | `_IMPLIED_ETA_BOUND = 12.0`, `_BISECTION_STEPS = 60` |
| 7-04 | An outcome resolving n checks enters at power 1/n, the others at recorded masses | CONFIRMED | module docstring |
| 7-05 | Drift capped in two paths, not in `predicted_success` | CONFIRMED | VERIFY #1 (known) |
| 7-06 | 50/50 vault-or-generated draw; generated checks held in the exam class | PARTLY | `teacher/delayed_draw.VAULT_SHARE = 0.5`; the hold not traced |
| 7-07 | The generated-check screen is lexical, not the Decider | CONFIRMED | `teacher/delayed_generated.REVEAL_JUDGE`; VERIFY #6 (known) |
| 7-08 | Fast-track: ≥ 2 clean full-marks answers and `Φ((μ − ln 3)/√V) ≥ 0.80` | CONFIRMED | `placement/rules.py` (`theta_known`, q 0.8, min 2) |
| 7-09 | `field.active_predictor` is locked to `"mastery_ekf"` | CONFIRMED | `config/schema.py` (Literal); `placement/predictor.active_predictor` |
| 7-10 | Placement and delayed checks see identical predictions per LO | CONFIRMED | consumer table |
| 7-11 | Quick-check gain depends only on (μ_L, V_L) | CONFIRMED | `LiveMasteryPredictor.conditional_gain` |
| 7-12 | The tap slope's prior is N(1, 1) | CONFIRMED | `TAP_SLOPE_PRIOR` |
| 7-13 | δ_gen updates from the EKF's `b + δ` on every generated check, whatever its propensity | CONFIRMED | `lesson_weight._update_source_offset` |
| 7-14 | Tie draws log 1/n; source draws 0.5 or 1.0 | CONFIRMED | `delayed_checks.pick_with_receipt`; `delayed_draw` |
| 7-15 | Lesson-weight priors (0, 1), 0.5, grid, Beta(1, 4), 0.5, tap map | CONFIRMED | `lesson_weight.py` L103–140 |
| 7-16 | Delayed defaults 3.0 / 7.0 / 14.0 / 0.9 | CONFIRMED | defaults 1098–1101 |
| 7-17 | Placement defaults 2 / 0.8 / 0.75 / 14 / 4 / 8; `DIAGNOSIS_WAIT_DAYS = 7` | CONFIRMED | defaults 693–700; `placement/rules.py` |
| 7-18 | Delayed checks pitch nearest 0.75 by the EKF's prediction | CONFIRMED | `delayed_checks._band_middle`, `pick_with_receipt` (`predictor: "mastery_ekf_item"`) |

### 8. Auxiliary models

| Id | Claim | Verdict | Evidence |
|---|---|---|---|
| 8-01 | Prefetch: ADF over a 5 × 5 (τ, σ) pooling grid, Thompson sampling | PARTLY | `POOLING_GRID` has 5 points, Thompson confirmed; the 5 × 5 shape not traced |
| 8-02 | Unseen sources get no β_src variance | CONFIRMED | VERIFY #20 (known) |
| 8-03 | The opening model trains only on built decisions | CONFIRMED | `figures/prefetch_model` (closed, built decisions) |
| 8-04 | No pause yet: no pause cost | CONFIRMED | module docstring ("Nothing measured: no cost") |
| 8-05 | Hints sample from the Decider's probabilities (`choice_policy = "sample"`); nothing learns from the logged propensities | CONFIRMED | default 545; `hints/report_adaptive.py` reads the ledger unweighted |
| 8-06 | `new_seed` hashes `time.time_ns():random.random()` (chooser.py:159) | CONFIRMED | `hints/chooser.new_seed` |
| 8-07 | Cue holdout 0.10; passage draw uniform 1/n | CONFIRMED | `cues.holdout_rate`; `workbench/passage_draw.py` |
| 8-08 | BM25 k₁ = 1.2, b = 0.75; RRF k = 60; two centering definitions | CONFIRMED | `practice_index/text.py`; defaults; VERIFY #3 (known) |
| 8-09 | `field`, `embedding`, local embeddings and learned fusion default off | CONFIRMED | defaults 413, 419, 432, 506 |
| 8-10 | `family_memory_state` rebuilt with no live reader | CONFIRMED | `substrate/rebuild_orchestrator` (`_run_family_memory`) |
| 8-11 | A built decision can log propensity 0.0 | CONFIRMED | `prefetch_model.Model.decide`; defect D6 |
| 8-12 | Prefetch and hint constants (priors, 64 draws, 10 builds, 30 min, 3 s) | CONFIRMED | `prefetch_model.py` L91–105; defaults |
| 8-13 | The pause model ignores other background consumers | NOT CHECKED | not traced |

### 9. System-level sections

| Id | Claim | Verdict | Evidence |
|---|---|---|---|
| 9-01 | §9.1.1: EKF consumers left on b = 0; rollouts multiply γ by the lesson mass | CONFIRMED | consumer table; NEW-3 |
| 9-02 | §9.1.2: EVSI excludes verbalized priors, minutes-only default, 60 min/nat over an unfitted ensemble | CONFIRMED | 6-04, 6-07, 6-06 |
| 9-03 | §9.1.4: `offer_effect` ranges; data-dependent ρ | CONFIRMED | NEW-1; VERIFY #8 |
| 9-04 | §9.1.4: `weight.posterior` 1-df Normal plug-in | CONFIRMED | NEW-2 |
| 9-05 | §9.1.4: κ₀ prior centre frozen at the first response; endogenous stops without availability covariates; EffectSlope n = 0; K follows latency | CONFIRMED | 5-13, 5-05, 5-07, 5-09 |
| 9-06 | §9.1.5: online fits train unweighted on self-selected rows (combiner, AD reading curves, SG2, κ₀, FSRS) | CONFIRMED | 5-18, 4-14, 5-19, 5-05, 1-14 |
| 9-07 | §9.1.3: AI-graded credit capped at ≤ 0.696 | PARTLY | every non-adjudicated grade |
| 9-08 | §9.1.3: spurious bucket variance and more authority for self-grades | WRONG | 2-08, 2-15 |
| 9-09 | §9.1.2: G3-4 leaves causal-probe episodes with zero EIG and frozen posteriors | PARTLY | 6-01 |
| 9-10 | §9.3 NEW-1 | CONFIRMED | NEW-1 |
| 9-11 | §9.3 NEW-2 | CONFIRMED | NEW-2 |
| 9-12 | §9.3 NEW-3 | CONFIRMED | NEW-3 (a placeholder; design) |
| 9-13 | §9.3 NEW-4 (three departures) | CONFIRMED | NEW-4 (as built; upstream not checked; lapse negligible at defaults) |
| 9-14 | §9.3 NEW-5 | PARTLY | cap confirmed; bucket noise and the self-grade comparison wrong |
| 9-15 | §9.1.5 / exec: almost no loop consumes propensities outside `weight.py`, `learned_tail.py`, `dose_report.py` | PARTLY | see "The other named items" |
| 9-16 | §9.4.3: `selection_rewards` only pre-filters the router's top-6 | PARTLY | also orders direct queues and the staged fallback |
| 9-17 | §9.4.1: the EKF feeds placement, quick checks, pitching, surprise, lesson weight | CONFIRMED | consumer table |
| 9-18 | §9.4.4: EffectSlope biases π_Q toward π_L; FQE resets per generator; ŵ pinned at 0 on missing returns | PARTLY | FQE and ŵ confirmed; the pull is through β's prior mean 0.2 with zero-mean α noise |
| 9-19 | §9.4.5: `family_memory_state` rebuilt without readers; probe coin tied to the stop coin | CONFIRMED | 8-10, 5-22 |
| 9-20 | §9.4.6: the Dirichlet-card EVSI machinery is unused | PARTLY | live at the non-router sites (6-11) |
| 9-21 | §9.5.1: AD4 absent | CONFIRMED | 3-11 |
| 9-22 | §9.5.2: no decay in canonical beliefs; no drift at AD prediction; `memory.py` unused; RE8 `S_eff` unbuilt | CONFIRMED | 3-07, 4-01, 4-04; `fsrs.retrievability` docstring names RE8 as the future change point |
| 9-23 | §9.5.3: nothing fits `grader_calibration_models` | PARTLY | 2-03 |
| 9-24 | §9.5.4: daily checks need unseen vault items; topics without get r_L = 0 | CONFIRMED | `router_objective/checks.py` docstring (a generation need is raised; nothing is generated there) |
| 9-25 | §9.5.5: `ad_selections`, hints and cue propensities have no IPS/DR report | PARTLY | cues do (`reader/reader_report`) |
| 9-26 | §9.5.6: TE8b (per-node lesson sequences) pending | CONFIRMED | `OPEN_LESSONS_ALGORITHM_VERSION = "mvp-0.87"` is TE8a; TE8b appears only as a future note |
| 9-27 | §9.3: the cited VERIFY items say what the assessment says (#1, #6, #7, #8, #9, #11, #12, #13, #15, #19) | CONFIRMED | `docs/paper/VERIFY.md`; #19's downstream effects (follow-up gate, SG2) not traced |

### 10. The ten questions' factual premises (the file has six)

| Id | Premise | Verdict | Evidence |
|---|---|---|---|
| 10-Q1 | The unfitted prior requires ≥ 2 clean AI-graded surfaces; one self-graded attempt certifies | PARTLY | first half confirmed (or three repeats of one surface); second half wrong (NEW-5) |
| 10-Q2 | b retired; AD the promoted predictor; placement, quick checks, pitching and lesson weight on the EKF | CONFIRMED | `adaptive_difficulty.promoted_predictor = true`; consumer table |
| 10-Q3 | FG1 probes single-use; G3-4 leaves card posteriors at the prior | PARTLY | single-use confirmed; G3-4 conditional (6-01) |
| 10-Q4 | `partial`-only reveals are non-priming | CONFIRMED | 2-11 |
| 10-Q5 | `weight.py`, the tail, the return slope and SG2 stay prior-dominated; the two-bin collapse and the κ₀ hand-over are bugs | PARTLY | the collapse is a defect (D2); the hand-over is documented design |
| 10-Q6 | AD4 unbuilt; a 14-day held-out cold probe exists | CONFIRMED | 3-11, 3-08 |

## Method notes

- Three throwaway calculations (not committed): NEW-1's null simulation (`dose_report.offer_effect`, 300 runs per
  cell), NEW-2's null simulation (`weight.posterior`, 4,000 runs per cell), and point calculations with
  `scheduling/fsrs`, `attempts/grader_calibration`, `diagnosis/robust_composition` and `probe_episodes._bayes_update`.
  Seeds were fixed; every number quoted above is what they printed.
- No vault, database or learner data was opened; the G3-4 facts about measured presentations come from the ledger's
  aggregate record.
