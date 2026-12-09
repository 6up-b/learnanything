# Monitoring sequences: design before rework (2026-12-08)

**Amendment A18 as drafted (`adaptive-difficulty-ad23.md`, commit `c57874c9de`) is withdrawn pending this design.**
The two monitoring commits stay on the branch unlanded. The adversarial review of that landing
(verdict: rework) found that the built betting sequence's intervals fail coverage and that its callers do not meet its
assumptions. This note settles, per caller, what the claim needs, which constructions are valid for it, and what each
measures. Nothing here is built.

These are report-only outputs: no stored decision, policy input, identity or projection reads them. Today's defect
in finding 8 is a 5.5–5.9% miss against a nominal 5%. D1's defect is a false "tested by randomized offers" label in up
to 40% of null runs. A small, clearly valid change is preferred to an ambitious one.

## 1. The review's reproductions, verified

Run on the branch tip `1217db095d` (the built sequence):

| # | Reproduction | Result here |
|---|---|---|
| 1 | `confidence_sequence([0.1]*2000, ranges=[(-1,1)]*2000)` | `lower = upper = 0.0998043`: a singleton excluding the true mean 0.1. **Confirmed.** |
| 2 | 100 × (+1) gives `[0.863, 1]`; then 100 × (−1) appended | `[0.0, 0.0]`: the empty-set fallback returns the sample mean, although 0 was rejected. **Confirmed.** |
| 3 | 10 × (+1) then 10 × (−1), ranges (−1, 1): running-average conditional mean 0 at row 20 | `[0.0607, 0.8474]` excludes 0. **Confirmed.** |
| 4 | 100 histories of 200 offers, default propensities, every outcome 1 (effect exactly 0), variant rows maturing first | 99 of 100 histories exclude 0 (the review: 98; another seed). **Confirmed.** |
| 6 | `confidence_sequence([10.0], ranges=[(0.0, 1.0)])` | a `RuntimeWarning`, then `lower = upper = 10.0`. **Confirmed.** |

Items 5, 7 and 8 were checked by reading:
- **Item 5, confirmed.** `matured_at` is the answer time, not when the outcome was known. `scoring._paired` orders by
  presentation id.
- **Item 7, confirmed.** A18 attributed local choices to the published method: the 512-point grid and the first-row
  initialization for varying ranges.
- **Item 8, confirmed.** `dose_report.analyse` calls `label` in production with the median first-dose gain, and
  `points_gain(0)` evaluates to about 6e-14, so the exact-zero guard never fires there.

## 2. Estimands and filtrations, per caller

A **running average** target is `μ̄_n = (1/n) Σ μ_i`, where `μ_i = E[X_i | F_{i−1}]` is each row's conditional mean. A
**common mean** assumes every `μ_i` is the same `m`. A **predictable-weighted average** is
`Σ λ_i μ_i / Σ λ_i`, with weights fixed before each row.

Rows may enter only in an order that does not depend on outcomes. A row's range must be known before it enters.

| Caller | The claim | Estimand it needs | Order rows may enter | Rows that never mature; regrades |
|---|---|---|---|---|
| AD comparison flags and their honest lines (`report._flags_and_lines`, `comparison_flag`) | "the live model is worse than the comparator on first attempts", recommending a switch | The running average of conditional log-loss differences. The forecasters adapt, so the `μ_i` vary; a common mean does not hold even under G-AD3-9's null | Attempt order. The outcome is the attempt's own category, available at the attempt, as replay derives it | An ungraded attempt has no row yet; it may enter only as a completed prefix (rows up to the first ungraded one). A regrade changes an earlier increment: the report recomputes from current grades, a limitation to state, not a valid sequential claim across revisions |
| The report's field-rule sequences (`report._field_rule`, beside each bootstrap) | The same comparison as above, on the "all" and first-attempt splits | The running average (the field rule itself is the bootstrap; the sequence is shown beside it) | Attempt order, completed prefix | As above |
| Dose report: `offer_effect`, the "tested by randomized offers" label (`label`) and the "helps when" lines (`helps_when_lines`) | "randomized offers showed this kind helps" | The running average of conditional offer effects. Effects differ by learner state, so a common mean does not hold | Draw order, completed prefix. A draw's propensities are fixed before it; its outcome matures a day or more later. Maturation order is outcome-dependent (item 4) | A draw whose cold check never comes blocks the prefix for good. Skipping it is complete-case selection, which can be informative if an offer changes whether the learner returns. A regrade changes an earlier increment |
| Forecast audit's paired intervals (`scoring._paired` → `history_report`) | H3 against a comparator on the same presentations; exploratory | The running average of paired log-loss differences | Presentation (serve) order, completed prefix: forecasts are frozen at serve and outcomes are delayed cold checks. Today it sorts by presentation id over resolved pairs, which splices late-resolved rows in | As for the dose report |

## 3. Constructions, and whether each is valid for these estimands

**(a) Fixed ρ-grid sub-Gaussian mixture.** For each fixed λ, Hoeffding's lemma on a predictable range gives
`E[exp(λ(X_i − μ_i) − λ²h_i²/2) | F_{i−1}] ≤ 1`, whatever the `μ_i`. So `exp(λ S_n − λ² V_n/2)`, with
`S_n = Σ(X_i − μ_i)` and `V_n = Σ h_i²`, is a supermartingale. The normal mixture over λ, and a fixed mixture over a ρ
grid with fixed weights, stay supermartingales.
- By Ville's inequality this is time-uniform for the **running average** (Howard, Ramdas, McAuliffe & Sekhon 2021,
  Ann. Stat., the sub-Gaussian normal-mixture boundary).
- Valid for every caller's estimand, given a completed-prefix order.
- It depends on the data only through `S_n` and `V_n`.

**(b) Betting / empirical Bernstein.**
- **The hedged-capital betting sequence as built** (Waudby-Smith & Ramdas 2024, JRSS-B, §4) tests `E[X_i | F_{i−1}] = m`
  for one `m` at every row. **It is not valid for a running average**: reproduction 3 above. The review cites the
  paper's Appendix E.5 on time-varying means. I could not consult the paper here (no network), so I make no claim from
  it beyond what the code and the counterexample show.
- **Empirical Bernstein with one fixed λ per mixture component** (Howard et al. 2021's sub-exponential form, mixed over
  a fixed λ grid) **is valid for the running average**. For a fixed λ, a global width bound `c ≥ b_i − a_i`, and a
  predictable `μ̂_{i−1}` in `[a_i, b_i]`, each row's factor
  `exp(λ(X_i − μ_i) − ψ_E(λc)(X_i − μ̂_{i−1})²/c²)` has conditional expectation at most 1. This is a derivation, not a
  citation:
  - Fan, Grama & Liu (2012) give `exp(tξ − ψ_E(t)ξ²) ≤ 1 + tξ` for `ξ ≥ −1` and `t ∈ [0, 1)`.
  - Then `(1 + λ(μ_i − μ̂)) exp(−λ(μ_i − μ̂)) ≤ 1`.

  But λ must stay below `1/c`, and a log-loss difference's width can reach `2 × 5.30`. The measured G-AD3-9 power is
  **0.0**, so this form is not viable for the comparison callers.
- **Predictable plug-in empirical Bernstein** (the paper's PrPl-EB bets, here on per-row ranges, with a per-row
  `t_i = λ_i(b_i − a_i) ≤ ½`) **is valid for the predictable-weighted average** `Σ λ_i μ_i / Σ λ_i`.
  - The same two inequalities apply row by row with predictable `λ_i`, so `Π exp(λ_i(X_i − μ_i) − ψ_E(t_i)ξ_i²)` is a
    supermartingale whatever the `μ_i`.
  - It is time-uniform, without a running intersection, because the target moves with the weights.
  - The paper states the construction for a common mean; the extension to the weighted average is derived here and is
    not quoted from the paper.
  - It is **not** valid for the plain running average (counterexample 2 below). It needs the estimand restated.

**(c) Keep today's sequence** (amendment A7's data-tuned normal mixture). It covers the running average, but its ρ moves
with the realized ranges. Adverse-null miss rate: **5.5%** (2,000 runs, below) and **5.875%** (20,000 runs, the
triage), against the nominal 5%. This would be recorded as a known limitation.

**(d) Dose report only: retire the anytime-valid "tested by randomized offers" claim.** The label is never shown, and
the "helps when" lines always carry the observational wording. The offer effect's estimate and its fixed-n 95% interval
stay, labelled descriptive.

## 4. Measured figures

The measurement scripts are outside the repository; the procedure and seeds are in section 6.
- Adverse null: ranges 0.01 for 500 rows, then 1, over 2,000 rows; Rademacher increments; mean exactly 0; 2,000 runs.
  A run counts as a miss if 0 is ever excluded, checked at every row.
- Dose null: the default propensities, Bernoulli(0.6) on every arm, 200 rows, 2,000 runs, checked at every row.
- G-AD3-9 and G-AD3-11 are run on their own seeds.

| | today (c) | (a) ρ-grid mixture | (b) EB, fixed λ, plain average | (b′) PrPl-EB, weighted average | built WSR betting (withdrawn) |
|---|---|---|---|---|---|
| Valid for the running average | no (ρ data-tuned) | **yes** | **yes** | no (valid for the predictable-weighted average) | no (common mean only) |
| Adverse null, missed at some row | 5.5% (5.875% at 20,000) | 1.4% | 0.5% | 1.3% | 4.2% |
| Counterexample 1: constant 0.1, covers 0.1 | pass `[0.028, 0.173]` | pass `[0.022, 0.178]` | pass `[0.091, 0.109]` | pass `[0.093, 0.107]` | **fail** (singleton 0.0998) |
| Counterexample 2: +1 ×100, −1 ×100, covers running average 0 | pass | pass | pass | **fail** `[0.145, 0.520]` (covers its weighted target 0.333) | "pass" only through the fallback |
| Counterexample 3: +1 ×10, −1 ×10, covers 0 | pass | pass | pass | pass (weighted target 0) | **fail** `[0.061, 0.847]` |
| Counterexample 6: 10 in a range [0, 1] | **fail** (an interval returned) | refused | refused | refused | **fail** |
| G-AD3-9 power (required ≥ 0.80) | 0.865 | **0.75 (fails)** | **0.0 (fails)** | 0.83 | 0.815 |
| G-AD3-9 null quiet (required ≥ 0.95) | 0.99 | 0.99 | 0.99 | 0.985 | 0.97 |
| Dose null (200 rows, any row) | 40% (D1, the triage) | 0.05% | not run | 0.25% | 1.3% (final read) |
| Dose, every outcome 1 (effect 0), draw order | not applicable | 0.0% | not run | 0.95% | 99% in maturation order |
| Dose power, 0.3 effect, 200 rows | not applicable | 0.0% | not run | 1.0% | 10% |
| Dose power, 0.3 effect, 1,000 rows | not applicable | 0.1% | not run | 31.3% | 40% |
| G-AD3-11 confounding, labelled "tested" (worked example / in-passage), floor 0.10 | 0.01 / 0.02 | 0.0 / 0.0 | not run | 0.0 / 0.0 | 0.02 / 0.005 |
| G-AD3-11 confounding, floor 0.30 | — | 0.0 / 0.0 | not run | 0.005 / 0.0 | 0.025 / 0.015 |
| G-AD3-11, interval covers 0 (floor 0.10; 0.30) | 0.945 / 0.93; 0.93 / 0.935 | unchanged | — | unchanged | unchanged |

Notes on the table:
- (d) shows no label, so G-AD3-11's "never tested" holds trivially and its coverage check is unchanged.
- G-AD3-8's flat flag and G-AD3-7's shrink gates were measured for today, (a) and the built sequence in the stopped
  report (0.0, 0.0 and 0.005; all pass), and not for (b′).

**Reading the table.**
- **Comparison callers.** The only construction valid for their running-average estimand and with any power is (a),
  and it fails G-AD3-9's registered 80% (0.75). The fixed-λ empirical Bernstein form is valid but powerless, because
  log-loss differences sit at the ends of wide ranges. (b′) passes G-AD3-9 but answers a different question, a weighted
  average with weights set from earlier data.
- **Dose report.** No valid construction reaches the "tested" claim at one learner's volume. The dose arm offers at
  most three draws a day and matured cold outcomes are fewer: (a) shows nothing by 1,000 rows, and (b′) shows a large
  0.3 effect in 1% of runs at 200 rows and 31% at 1,000.

## 5. Recommendations

1. **Dose report (D1, C7): option (d), retire the "tested by randomized offers" claim.**
   - Why: it is the smallest change and clearly valid, since it makes no claim. No valid construction reaches the label
     at realistic volume. Draw-order completed prefixes, never-maturing draws and regrades would each need their own
     design.
   - `label` always returns the observational wording, and the "helps when" lines lose "tested".
   - C7 becomes moot, because `label` no longer compares a sign. Its fix as built is withdrawn with A18.
   - The offer effect's estimate and fixed-n interval stay in the report as descriptive.
   - G-AD3-11's confounding gate passes trivially. Its coverage condition is unchanged.
2. **AD comparison flags and the report's field-rule sequences (finding 8): an owner decision.** The simplest
   construction valid for their estimand is (a), and it **fails G-AD3-9's registered 0.80 power (0.75)**. The choices:
   - **(a)**, with G-AD3-9 recorded as a failing pre-registration, as the other failing gates are.
   - **Keep today's (c)**, with its measured 5.5–5.9% adverse-null miss recorded as a known limitation.
   - **(b′)**, restating the flags' estimand as a predictable-weighted average of first-attempt differences.
   - My recommendation is **(a)**: it is the only option valid for the claim as specified, and a failing gate is
     already the project's way to record a monitor that cannot meet its registration. Whichever is chosen, the inputs
     enter as a completed prefix in attempt order, out-of-range or non-finite rows are refused, and the inversion is
     outward. (a)'s boundary is closed form at each ρ, so the inversion is a monotone root-find.
3. **Forecast audit's paired intervals: option (a)**, in presentation order over the completed prefix (not sorted
   resolved pairs). It is valid for its estimand, and no gate depends on its power. The report already calls every
   comparison exploratory. This follows whatever is decided for the flags only if the owner wants one construction
   everywhere.
4. **Records.**
   - A18 is withdrawn.
   - A replacement amendment states the estimand per caller, the construction, and that it is made after the reported
     results. It separates published defaults from local choices: the ρ grid and its weights, the completed-prefix rule,
     the refusal of invalid rows.
   - Tests assert validity directly: the counterexamples, and the adverse null with continuous monitoring, not only
     reproduced figures.
   - Finding 8, D1 and C7 stay open in the ledger until then. Their withdrawn fixes are reverted when the rework lands.

**Needs the owner:**
- The comparison flags' choice among (a) with a failing G-AD3-9, (c) with a recorded 5.5–5.9% miss, or (b′) with a
  restated estimand.
- Confirmation of (d) for the dose report.

## 6. Procedure and seeds (reproducing section 4)

The constructions were implemented in a measurement script: the formulas in section 3; `ψ_E(t) = −log(1 − t) − t`.
- **(a)**: `ρ_k = 10⁻³ · 4^k`, `k = 0..11`, equal weights; interval by bisection on the boundary.
- **(b)**: `λ_k = 2^{−k}/c`, `k = 1..60`, weights `1/(k(k + 1))`, both signs halved. `c = 2` on the adverse design and
  `2 × 5.30` for log-loss differences.
- **(b′)**: the PrPl bet `λ_i = min(sqrt(2 log(2/α)/(σ̂²_{i−1} i log(1 + i))), ½/(b_i − a_i))`. The running mean and
  variance use priors at the first row's midpoint and squared half-range. `μ̂` is clipped to each row's range. The
  interval is `(Σ λ_i X_i ± (log(2/α) + Σ ψ_E(t_i) ξ_i²)) / Σ λ_i`.
- **Adverse null:** `numpy.random.default_rng(2026)`, 2,000 runs.
- **Dose null:** seed 2026, 2,000 runs. All-ones design: seed 4, 2,000 runs. Power: seed 7, 1,000 runs each at 200 and
  1,000 rows.
- **G-AD3-9 and G-AD3-11:** the gates' own seeded functions in `learnloop.sim.ad_gates`, with
  `monitoring.confidence_sequence` (or `dose_report.offer_effect`, in draw order with the predictable range) substituted.
- **Today's column:** `bc5aae0565`.
