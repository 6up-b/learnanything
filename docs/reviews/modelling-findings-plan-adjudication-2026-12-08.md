# Adjudication of the outside review of the modelling findings fix plan (2026-12-08)

The review is `modelling-findings-plan-review-gemini-2026-12-08.md` (Gemini; it read the code and ran nothing). Its
subject is the plan in `modelling-paper-findings-triage.md` (observations 1 to 22, D1 to D6, the landings and owner
questions 1 to 13). Owner, 2026-12-08: "for open questions, take the reccomended answers after asking agy neon if this
is the best approach or if there is another way to approach it/something that was missed." So a recommended answer
stands unless the review shows, and the code or the mathematics confirms, that another answer is better.

Every point below was checked against the code at `30e6dec45c`. Where a claim was statistical and cheap to test it
was run (seeded, small, in a memory-capped scope; no model calls, no vault data); the scripts are described with
each point, and the cheap ones that became tests are in `tests/test_modelling_findings_*.py`.

Verdicts: **confirmed**, **partly** (right in substance, wrong or overstated in a detail that matters), **wrong**,
**not checkable here**.

## Summary

| Point | Verdict | What changes in the plan |
|---|---|---|
| Q1 (tags: move 16, D4, cap-only 17, 22d out of the rebuild) | confirmed | Landing 3 keeps only what replay re-derives: 1, 15, 19, D3 (and 7, 9 if coupling is on anywhere); 16, D4 go to landing 4; 17 to the untagged landing; 22d's Stage 3 to the untagged landing, its threshold to the owner. |
| Q2 (coupling: b-matching; order dependence remains; derived AD state) | confirmed | 9's fix is a greedy symmetric b-matching, not "either side's top three"; the spec records that lazy regression stays order dependent beyond one-to-one pairs; if coupling is on anywhere, 7 and 9 need a whole-vault rebuild (AD's tables are DERIVED), not landing 4. |
| Q3 (runaway guard) | confirmed | None. |
| Q4 (stop acceptance: a `through` bound; scope stated) | confirmed | The shared per-decision reader takes an upper time bound; the acceptance Beta counts every stop that names a decision, the κ0 likelihood only traced ones (each needs what the other cannot use); stated in the fix. |
| Q5 (the LCB cap is a no-op on certification mass) | confirmed | The triage's consequence for 17 was wrong: certification mass is `m·min(c, c_LCB)`, so a disagreeing clarification already banks `m·c(post)` (0.294) below an agreeing one (0.760); the cap moves no mass. 17 becomes a write-time invariant (with C6), untagged, no rebuild. |
| Q6 (ρ grid: pre-register, root-finding, a tighter alternative) | partly | Adopted: a pre-registered grid derived from each caller's range bounds, solved by bisection; the mixture's boundary is 14–19% wider than the oracle ρ (measured), a little more than the review's 10–15%; G-AD3-9's power must be re-checked under it (not run here). |
| Q7 (surprise: keep `P_before`; gate diagnostics split; miss cause) | confirmed | The fix changes only the KL's and the IRT-off predictive variance; `posterior_delta["P_before"]` stays undrifted (the lesson weight reads it); the shadow rebuild reports the restored gate diagnostics' old KL and the miss-cause z-scores. |
| Q8 (slopes double-count rungs) | confirmed | 22(c)'s fix filters to `HISTORY_SUBJECT` as well as to the first-attempt split; new row MP-30. |
| Q9 (admission gate: Stage 3 too; fold into landing 4; all built-in cards pass) | partly | Stage 3 reads authored rows too (argmax-invariant under today's symmetric channel, so switching it moves nothing); but the claim that all nine built-in cards clear 0.25 after composition is **wrong**: `proof_skeleton` composes to 0.2267. Switching the separation stage would refuse every newly generated proof-skeleton family. The threshold on composed rows returns to the owner; the safe default (authored rows, as now) stays. |
| Q10 (D1: ranges are not constant; Hoeffding is powerless; betting/EB) | confirmed | The triage's "constant range, so ρ is fixed" was wrong (2 or 3 feasible variants give 0.9 or 0.8 on `none`). With predictable Hoeffding ranges the sequence cannot exclude 0 at n = 200 even for the largest possible effect (half-width 1.207 > 1). D1's fix becomes the predictable range in a pre-registered betting sequence (measured: valid, with power). Also: the live "helps when" lines read the same sequence, not only `label`. |
| Q11 (D2: the t reference freezes `w`; floor CR1 by the i.i.d. variance) | partly | The t reference is rejected: measured with exact integration it still collapses at two bins near the prior (the triage's grid hid it) and keeps `w` near the prior under real effects (8% vs 84% moved at two bins, 92–94% vs 95–100% at ten). "Frozen at 0.80" is overstated (0.631 measured). Adopted: `max(V_CR1, V_iid)` in the Normal update, no other constant; the review's ν0 = 4 shrinkage and `G_eff ≥ 4` gate are hand-set constants and are not adopted. |
| Q12 (D5: a lucky guess would certify) | confirmed | The exemption is not adopted now: one correct option-letter pick would bank a full unit and certify a cell in one attempt. The three records are corrected (untagged) and the exemption returns to the owner with NEW-5's certification bar. |
| Q13 (D6: exact quadrature instead of the 64 draws) | confirmed | The propensity becomes the exact one by quadrature (checked against 200,000 draws); the deciding draw and every decision stay as they are; with no measured pause cost it is exactly 1. |
| B1 (landing 2 before landing 5) | confirmed | Kept. |
| B2 (landing 3 overloaded) | confirmed | As Q1. |
| B3 (landing 5's fallback tag is wrong) | confirmed | As Q2. |
| B4 (no separate landing for 22d) | confirmed | Stage 3 goes untagged; the threshold waits for the owner. |
| B5 (retire `hybrid_keep` in a tagged landing) | confirmed | 21 rides in landing 3, whose tag moves the effective-defaults golden anyway. |
| B6 (two tags) | confirmed | Kept. |
| C1 (`_normalize` keeps whitespace runs) | confirmed | New row MP-29 and a fail-first test; fixed with 16 in landing 4. |
| C2 (rungs pooled in the slopes) | confirmed | MP-30 (with 22(c)); untagged. |
| C3 (variant request restarts the review log's clock; `first_review`) | partly | The clock part is confirmed (MP-31, test); `first_review` is set wrong but nothing reads it. Fixed with D3. |
| C4 (`required_capabilities_for_facet` ignores modality) | confirmed | MP-32 and a test; fixed with 14 (its readers are displays). |
| C5 (virtual projection drops the cross-covariance of two new coupled facets) | confirmed by reading | MP-33; reached only with coupling on; landing 5. |
| C6 (adjudication's `certainty_discount`) | confirmed | MP-34 and a test; no numerical decision consumer uses the column; untagged with 17. |
| C7 (`label` treats a flat curve as positive) | partly | MP-35 and a test; reached only by the simulation gate, and a curve of exactly 0.0 needs both coefficients exactly 0; with D1. |
| C8 (no `created_at <= now` bound in the stop and return readers) | partly | MP-36; no historical caller exists today (every caller passes the real now), so latent; the bound comes with 11. |
| C9 (Stage 3 on authored rows) | confirmed | Same as Q9's first part. |

## Evidence

### Q1. Which findings belong in the whole-vault rebuild

`ops/upgrades.py`: `whole_vault_rebuild` runs `rebuild_all_derived_state`, which clears and re-derives every DERIVED
table. Checked what each finding moves:
- **16**: span withholding, reveal debits and the generated-check screen all act at display or screen time and are
  recorded as they happen; replay does not recompute them. Forward-only (the triage itself said so in §16).
- **D4**: the anchors are read live by `recall_targets.load_anchors` at each due read; nothing stores them.
- **17**: see Q5: the cap moves no computed mass; only the stored column of new adjudications.
- **1, 15, 19, D3**: the lesson-weight state, the misconception registry statuses (`substrate/replay.py` re-derives
  them), `attempt_surprise` (DERIVED, recomputed by replay) and the router outcome view (DERIVED, built from the review
  log) all move under a rebuild.

So the rebuild tag is cleaner with only 1, 15, 19 and D3. Confirmed.

### Q2. Coupling

- **Union is wrong.** "Either side's top three" lets a hub named by ten LOs keep ten partners, breaking §5.10's "at most
  3 coupled LOs per LO". Confirmed. A greedy symmetric b-matching (pairs sorted by strength, then by id; keep a pair
  while both ends have fewer than `MAX_COUPLED`) is symmetric, respects the cap and uses no other constant.
- **Order dependence remains.** Ran `VaultStructure.fixed` with symmetric couplings L↔M1, L↔M2 (both named both ways,
  strength 1.0): at the most-coupled grid row `corr₀(F:f, F:g1)` is 0.75 when f is created before g1 and 0.5303 when g1
  and g2 come first (χ_C/√2). Confirmed: lazy sequential regression is order dependent whenever a facet has more than
  one coupled partner; fixing 9 removes only the asymmetry's share. The spec should record it.
- **Tag if coupling is on.** `db/table_roles.py`: `ad_state` and `ad_attempt_trace` are DERIVED, owned by the
  `adaptive_difficulty` replayer (`substrate/rebuild_orchestrator.py`). So if any vault has `learned_coupling` on, 7
  and 9 change derived history and need a whole-vault rebuild, not the decision successor. Confirmed; the triage's
  fallback was wrong.
- Deduplicating in `_regression` and `np.add.at` in `Bank.virtual` give the same algebra; doing both is harmless.

### Q4. Stop acceptance

`stop_coin.offers` keeps only decisions traced with `chosen_ref == STOP` (it needs each trace's gain), while
`_decision_stop_responses` returns every decision a receipt names; neither bounds `created_at`. Confirmed. The plan now
states the scope (the Beta counts every offered stop that names a decision; the κ0 likelihood only the traced ones)
and gives the shared reader an upper time bound.

### Q5. The certification mass of a bounded-trust clarification

`effective_observation.EffectiveObservation.epistemic_factor = min(1, c_LCB / c)` with `c = c(posterior)`, and
`canonical_projection.p0_effective_evidence_mass = effective_mass · c`. So `m_P0 = m_type · min(c, c_LCB)`. When
`c_LCB > c` (the defect), `m_P0 = m_type · c`; after a cap at `c`, `m_P0 = m_type · c`: identical. Checked every other
reader: `field/outcomes` reads `effective_mass` (`m_type · min(1, c_LCB/c)`), also 1 either way; no reader uses the
stored LCB as a number otherwise. Confirmed: the cap is a no-op on every computed quantity.

The triage's consequence was therefore **wrong**. At the test's numbers (base certainty 0.696, trust 0.5) an agreeing
clarification banks `0.760 · m` and a disagreeing one `0.294 · m`: the disagreeing one is not overstated; the spread of
its posterior already lowers its mass. What remains is a stored value that breaks the LCB's own contract. The plan now
fixes it as a write-time invariant (`shared_certainty_lcb = min(certainty_value, c(posterior))`, with C6), untagged.
The review's alternatives (a multiplicative trust discount) would be a new rule for clarifications, not a defect fix;
nothing in the records asks for it.

### Q6. The ρ grid

A discrete mixture of the normal-mixture supermartingales over a fixed grid with fixed weights is a nonnegative
supermartingale (a convex combination of them), so Ville's inequality holds at every n: confirmed. Measured the
boundary of a 12-point geometric grid (`10⁻³·4^k`, equal weights, inverted by bisection) against the best single ρ for
each V: 1.16, 1.147, 1.143, 1.147, 1.191 times wider at V = 0.1, 1, 100, 10⁴, 10⁵. The review's "10–15%" is a little
low. The owner's rule on constants applies to the grid: it must be derived from the callers' range bounds (the
smallest and largest variance process each caller can reach at its pre-registered horizon) and pre-registered with
that reason. Whether G-AD3-9 keeps 80% power under the wider boundary was **not checkable here** (it needs the AD gate
harness); the plan makes it a precondition of the amendment, with a betting or empirical-Bernstein sequence as the
fallback if power drops, as the review says. `test_08_the_vectorized_boundary_is_the_codes_boundary` pins the single-ρ
boundary and changes with the fix.

### Q7. Surprise

`learner/lesson_weight.py` reads `posterior_delta["P_before"]` to rebuild a check's trajectory and drifts it itself
(`_interpretation_variance`), so `P_before` must stay the stored, undrifted variance. `substrate/replay.py` restores
each attempt's gate record after the attempt replays, so after a rebuild `attempt_surprise.bayesian_surprise` holds the
new KL while the restored `gate_diagnostics_json` keeps the KL the live gate saw; `router_objective/miss_cause.py` reads
`bayesian_surprise` for its reference distribution. All confirmed by reading.

### Q8 and C2. The history report's slopes

`adaptive_difficulty/history_forecast.py` writes two receipts per drawn presentation (the anchor `H3` and the drawn
rung) with the same `versions` (`"prompt": PROMPT_VERSION` for every rung), and `scoring.history_report` groups the
slopes by `model|prompt` only. So each drawn presentation's outcome enters the slope fit twice, once per rung.
Confirmed. No test: building forecast receipts and resolutions is heavy for a report line, and the fix is a filter.

### Q9 and C9. The admission gate

Ran every built-in default card (`FAMILY_DEFAULT_ROWS`) through `validate_and_compile_card` and
`instrument_conditionals`: the composed separation is exactly 0.88 (0.875 for `minimal_recall`) or 0.76 (long-form)
times the authored one, as the review derives; but `proof_skeleton` (long-form, authored 0.2982) composes to
**0.2267**, below 0.25. The review's "all 9 still clear 0.25" is wrong, and the consequence matters: the gate runs when
a family's instances are generated (`probe_instance_generation.run_llm_family_gate`), so switching the separation stage
to composed rows would refuse every newly generated proof-skeleton family, starving that probe kind. The threshold
(0.25, hand-set) was chosen for authored rows. Stage 3's argmax is invariant under the symmetric channel (each outcome
column is an increasing affine map), so moving it to composed rows changes nothing today and is safe untagged.

### Q10. The dose report's sequence

- `scheduling/randomization_layer.reading_dose_propensities`: with two feasible variants `none` gets 0.9, with three
  0.8, so the predictable range differs between rows. The triage's "constant, so ρ is fixed" was wrong.
- With the predictable range `(−1.25, 10)` on every row, `confidence_sequence`'s half-width is 1.207 at n = 200 and
  0.561 at n = 1,000. The effect lies in [−1, 1], so at n = 200 no data can exclude 0. In a seeded simulation (300 runs,
  read every 5 rows) the predictable-range Hoeffding sequence excluded 0 in none of the runs, at Δ = 0, 0.2 or 0.3,
  n = 200 or 1,000. A two-sided betting test on the same predictable range (predictable bets capped at half the
  inverse range so capital stays positive) rejected a true null in 0.7% (n = 200) and 2.7% (n = 1,000) of runs, and a
  0.3 effect in 60% at n = 1,000. Confirmed: the review's alternative is valid and has power where Hoeffding has none.
  The bet cap and the betting rule must be pre-registered with their reason (the owner's rule on constants).
- The live "helps when" lines (`dose_report.helps_when_lines`) also read `sequence["lower"] > 0`, so D1 reaches the
  live report, not only `label`; the triage named only `label`. Corrected.
- Maturation order: rows are read in draw order with pending outcomes skipped, so a later-maturing earlier row is
  spliced into the prefix. Partly: plausible as a threat to the time-uniform guarantee, not simulated here; the fix
  orders increments by when their outcome became known.

### Q11. The router weight's variance

Ran the triage's t reference with exact adaptive integration (prior N(m₀, s₀²) times a Student-t likelihood, scipy
`quad` with the spike and the prior mode as break points) instead of the triage's fixed grid:
- At two bins, D̄ near the prior and a tiny CR1 variance it still collapses: w = 0.133 (D̄ = −0.02, sd 10⁻⁶), 0.103
  (D̄ = −0.01). The fixed grid (spacing 10⁻⁴) could not see the spike. Confirmed.
- Under real effects it resists the data: at ten bins and a 5-sigma mean (D̄ = −0.10, se 0.02) w = 0.631 (the known-
  variance Normal update gives 0.191). The review's "frozen at 0.80" is overstated; the resistance is real.
- Null and power runs (n = 100 per null run, 2,000 or 1,000 runs; effects with the mean as informative as the prior):

| | code | `G/(G−1)` | `max(CR1, V_iid)` | t reference (exact) |
|---|---|---|---|---|
| null, two bins, R = 1,000: near a bound | 10.5% | 7.2% | 0.0% | 0.6% |
| null, two bins, R = 100 | 20.5% | 15.7% | 0.0% | 0.3% |
| null, five bins, R = 100 | 1.5% | 1.0% | 0.0% | 0.0% |
| effect −3 s₀, ten bins: w moved below 0.5 | 96.4% | 95.6% | 94.6% | 92.2% |
| effect −5 s₀, ten bins | 100% | 100% | 100% | 94.2% |
| effect −3 s₀, two bins | 96.2% | 86.6% | 84.0% | 8.0% |

- With correlated scores (a shared component within blocks of ten decisions, 30% or 70% of the variance), the floor
  reached a bound in 1.8% and 4.8% of null runs at R = 10 and 0% at R = 100; the code 13–21%.

So the floor `max(V_CR1, V_iid)` is the better amendment: no constant of its own, Normal-Normal, and it moves with real
effects. Its premise is that scores in one window are nonnegatively correlated (they share uses of overlapping 14-day
windows), in which case the variance of the mean is at least the i.i.d. variance; with negative covariance it could be
smaller, and the floor would then be conservative, not anti-conservative. The existing `prior_zero_variance` fallback
applies after the floor: when `max(V_CR1, V_iid)` is 0 (every closed score equal), the posterior stays at the prior, as
the code does today for a zero CR0 variance. (Corrected 2026-12-08 after the branch review: an earlier wording said
within-window correlation can only exceed the i.i.d. variance, which holds only for nonnegative covariance, and did not
state the fallback.) The review's ν₀ = 4
shrinkage and `G_eff ≥ 4` gate are hand-set constants and are not adopted. The triage's recommendation is changed. The
options test (`test_d2_what_each_amendment_does_in_the_null_simulation`) now simulates the floor instead of the grid t
reference.

### Q12. Deterministic grades

`goals/certification.py: DEMONSTRATED_CREDIT = 1.0`; `capability_mapping.certification_credit` credits an unassisted
direct observation its pseudo-mass, and an `independent_attempt` carries mass 1.0. With the exemption, one correct
option-letter pick banks the whole unit and its cell is Demonstrated, while a model-graded answer banks 0.696 and needs
a second surface group. Guessable formats (multiple choice) are exactly where `_try_deterministic_grade` applies
(`grading.deterministic_recognition_grade`: recognition and multiple choice only). Confirmed: the exemption, alone,
would make the easiest evidence the strongest, the inversion `certain_grade_helpers.py`'s docstring records as removed
since mvp-0.8. Also confirmed: `dont_know` answers carry `grading_source = "deterministic"` (`attempts.py`), so a
source-wide exemption would also move every don't-know's negative mass. Answer now: correct the three records to say
deterministic grades go through the channel like any grade (untagged), and return the exemption to the owner with
NEW-5's certification bar.

### Q13. Prefetch propensities

`figures/prefetch_model.Model._draw`: with no measured blocked minutes the cost is 0 and `p_open · wait > 0`, so every
draw builds and the propensity is exactly 1. With a cost, given the opening grid point the opening logit is a 1-D
Normal and the pause logit an independent 1-D Normal, so `P(build) = Σ_g w_g ∫ φ(η_p) Φ((m_g − logit(B σ(η_p)/W))/√v_g)
1{B σ(η_p) < W} dη_p`. Computed it with 64 Gauss-Hermite nodes for the D6 test's model: 0.07209; 200,000 draws of
`_draw` gave 0.07246 ± 0.00058. Confirmed. The pooled estimator `(K + A)/65` the triage recommended has IPS expectation
`1 − (1 − p)^65` (the inverse-binomial identity), a 48% attenuation at p = 0.01; the exact propensity has none and keeps
every decision.

### B5. `hybrid_keep`

Every tag adds its line to `tests/goldens/effective_defaults.toml`, so retiring `diagnosis.hybrid_keep` in a tagged
landing costs no extra golden churn. Confirmed; 21 rides in landing 3.

### C1. `_normalize`

`tutor_qa._normalize` is `re.sub(r"[^a-z0-9 ]+", " ", text.lower()).strip()`: ", " becomes two spaces. `states_key("…
true, false, false.", "True False False")` returns False (the 16-character key is not a substring of "true  false
false"). Confirmed; it is also why the substring case missed the first test of observation 16. Test
`test_c1_a_key_shown_with_different_punctuation_is_stated`.

### C3. The review log's clock at a variant request

`attempts.attempts`: a variant request keeps the item's state, `last_attempt_at` included ("the forgetting clock is
not restarted either"); `review_log_from_attempts` sets `last_seen` on every row, so the next review's elapsed days
count from the request. Test `test_c3_a_variant_request_does_not_restart_the_elapsed_clock` (6 days instead of 12).
`first_review` is set before `applies_review` is considered, but no code reads `first_review`: partly.

### C4. Required capabilities

`goal_certification.required_capabilities_for_facet` walks `recipe_components` (every `all_of`, `any_of` and
integration component) with no modality filter. Test `test_c4_a_facilitating_component_requires_no_capability`
(`('method_selection',)` required by a facilitating component). Its readers (`facet_demonstration` in the goal
projection, the capability grid, the facet diagnostics and the headline) are displays.

### C5. Two new coupled facets on one item

`state.View.projection` virtualizes each not-yet-created coordinate against the existing ones only, so two new facets
on one item get no covariance with each other, while `View.ensure` creates the second regressed on the first.
Confirmed by reading; reached only with coupling on. No test (it needs a coupled multi-facet item spec).

### C6. `certainty_discount`

`append_adjudication` writes `certainty_value` into `certainty_discount` too; `_interpretation_values` writes
`reading.certainty`. Test `test_c6_an_adjudications_certainty_discount_is_its_posteriors_certainty` (0.495 against
0.294). It is copied forward when a head is re-pointed, and no numerical decision consumer uses it; raw traces, CLI grading receipts, the SQLite inspector and dataset exports (rows and JSONL hashes) differ between old-style and new-style rows, while derived credit and decisions do not (corrected 2026-12-08 after the branch review: an earlier
wording said nothing reads it).

### C7. A flat curve

`label(0.0, {"sequence": {"n": 10, "lower": 0.1, "upper": 0.5}})` returns "tested by randomized offers". Test
`test_c7_a_flat_curve_never_agrees_in_sign`. Only `sim/ad_gates.py` calls `label`, with a curve of drawn coefficients,
so exactly 0.0 is a measure-zero event: partly.

### C8. Time bounds

`objective_inputs._stop_accept`, `_return_gaps` and the `stop_coin` readers read every row. Their callers
(`objective_chooser`, `learner_probe`, `calibration_report`) all pass the real now or no time at all, so no future row
exists to read today. Partly: latent; the bound comes with 11, for any later as-of evaluation.

## Not checked here

- G-AD3-9's power under the ρ-grid mixture, and the other AD gates (they need the simulation harness).
- The review's citations (Dawid, O'Hagan, Howard et al., Waudby-Smith and Ramdas) were not looked up; the claims that
  matter were tested directly instead.
- Whether any vault has `learned_coupling` on (the owner's vaults are not opened).
