# Review of the Modelling Findings Fix Plan (2026-12-08)

Subject: `docs/reviews/modelling-paper-findings-triage.md` (findings 1–22, D1–D6, Landings 2–6, and Owner Questions 1–13), reviewed against the code in `src/learnloop/`, the fail-first tests `tests/test_modelling_findings_*.py`, `docs/algorithm-change-playbook.md`, `docs/specs/spec_router_objective_v1.md`, `docs/specs/spec_adaptive_difficulty_v1.md`, `docs/reviews/adaptive-difficulty-ad23.md`, `docs/reviews/modelling-assessment-adjudication-2026-12-08.md`, `docs/reviews/refactor-bug-ledger.md`, and `tests/goldens/effective_defaults.toml`.

No database, vault, test suite, or network resource was accessed. All code references below were verified by direct source inspection.

Classification shorthand used alongside each verdict:
- **(a)** the recommendation is wrong (fails its stated mathematical, statistical, or architectural goal, or creates a worse defect);
- **(b)** the recommendation is valid, but another choice or concrete modification is better;
- **(c)** the recommendation is fine.

---

## Summary Table (Questions 1–13)

| Q# | Topic (Findings) | Verdict | Class | The One Change to Make |
|---|---|---|---|---|
| 1 | Tags for this stage (Landings 3–4) | Agree with a change | (b) | Move non-rebuilt items (`16`, `D4`, and cap-only `17`) out of the `whole_vault_rebuild` tag into the `idempotent_projection` tag, and drop Landing 6's separate tag. |
| 2 | AD coupling (7, 9) | Agree with a change | (b) | For Finding 9, rule out union top-3 (violates degree $\le 3$); use greedy symmetric b-matching (or mutual top-3) and note that `Bank._regressed` stays order-dependent beyond 1-to-1 pairs. If any vault already has `learned_coupling` on, fold into Landing 3 (`whole_vault_rebuild`), not Landing 4. |
| 3 | Runaway guard (10) *(answered)* | Agree | (c) | None (already built in Landing 1). |
| 4 | Stop acceptance scope (11) | Agree with a change | (b) | Add a `created_at <= now` bound to the shared `_decision_stop_responses` reader (fixing `stop_coin` replay peeking too) and explicitly specify whether non-trace `stop_decision_id` rows count. |
| 5 | Bounded-trust clarifications (17) | **Disagree** | **(a)** | Do not rely on `min(certainty_value, c(posterior))` to change certification mass—it is a mathematical no-op on `p0_effective_evidence_mass`. Either state an explicit multiplicative trust discount (e.g., `trust * c(posterior)` or ensemble-propagated LCB) or treat the cap as a write-time stored-column invariant with no rebuild. |
| 6 | Confidence sequence (8) | Agree with a change | (b) | Pre-register the exact geometric $\rho$-grid covering both log-loss ($10^{-3}$) and IPW ($10^4$) scales with 1D monotone root-finding; evaluate a predictable-plug-in Empirical Bernstein / betting CS if `G-AD3-9` power drops below 80%. |
| 7 | Surprise history (19) | Agree with a change | (b) | Keep `posterior_delta["P_before"]` as undrifted `prior.logit_variance` (for `lesson_weight`), document the post-rebuild split between `attempt_surprise.bayesian_surprise` and restored `gate_diagnostics_json` (read by `gate_fit`), and include `router_objective/miss_cause.py` in the shadow check. |
| 8 | History report slopes (22c) | Agree with a change | (b) | Filter `history_report`'s slope loop to `HISTORY_SUBJECT` (`llm_history_v1:H3`) (or key by forecaster rung) as well as splitting `first_attempt` vs `repeats`—currently every drawn presentation is double-counted across paired rungs. |
| 9 | Probe admission gate (22d) | Agree with a change | (b) | Switch both Stage 2 (separation) and Stage 3 (reverse matching) in `run_family_admission_gate` to `instrument_conditionals(instrument)`, and fold into Landing 4 rather than minting Landing 6. |
| 10 | Dose report sequence (D1) | Agree with a change | (b) | Drop the false premise that `(-1/p_none, 1/p_v)` makes $\rho$ constant (propensities vary across sections and policy changes); adopt a predictable-plug-in Empirical Bernstein / betting CS (or AIPW-centered increments) if the badge is meant to be reachable at $n=1$. |
| 11 | Router weight variance (D2) | **Disagree** | **(a)** | Reject Normal prior + $t_{G-1}$ likelihood (suffers O'Hagan/Dawid outlier rejection that freezes $w$ at `0.8` even under a 10-bin 5-sigma true effect, and still collapses at $G=2$ for small $|\bar{D}|$). Shrink/floor CR1 toward the within-sample variance $\hat{V}_{\text{iid}}$ (e.g., $\max(\hat{V}_{\text{CR1}}, \hat{V}_{\text{iid}})$ or scaled-Inv-$\chi^2$ shrinkage) with an effective-bin floor. |
| 12 | Deterministic grades and channel (D5) | **Disagree** | **(a)** | Do not exempt `grading_source = "deterministic"` in Landing 3 before NEW-5 settles the certification bar—`canonical_projection.py` has no MC/recognition guess discount, so a single lucky 1-in-4 MC guess would certify in 1 attempt while an AI-graded proof still needs 2 surfaces. Defer to NEW-5 (or fix docstrings now). |
| 13 | Prefetch propensities (D6) | **Disagree** | **(b)** | Replace the 64-draw Monte Carlo propensity entirely with exact 1D numerical quadrature over `eta_pause` (closed-form $\Phi$ over `eta_open` per grid point; exact `1.0` when `blocked_minutes` is zero)—zero bias, zero MC variance, faster, and leaves seen-source decisions untouched. |

---

## A. Detailed Review of Questions 1–13

### Question 1 — Tags for this stage (Landings 3 and 4)

- **Verdict:** **Agree with a change** *(b: valid split, misassigned findings)*.
- **Reasoning:** Under `docs/algorithm-change-playbook.md` step 3 and `src/learnloop/ops/upgrades.py` (`UPGRADES`), separating `Link(tag, whole_vault_rebuild)` from `Link(tag, idempotent_projection)` is the right architecture: `whole_vault_rebuild` invokes `substrate/rebuild_orchestrator.py:rebuild_all_derived_state`, which clears and reconstructs every `DERIVED` table in `DERIVED_STATE_REPLAYERS`, whereas `idempotent_projection` runs only `activate_p0_projection` for forward-looking decision changes. Keeping them separate lets `learnloop rebuild --shadow --json` isolate historical state deltas cleanly.
- **What the recommendation misses:** As currently drafted, Landing 3 (`whole_vault_rebuild`) contains items that do **not** change any table re-derived by `rebuild_all_derived_state`:
  - **Finding 16** (`tutor/tutor_qa.py`, `teacher/delayed_generated.py:SCREEN_VERSION`) only affects future screens, tutor span withholding, and reveal debits (`triage` §16 itself classifies it as `idempotent_projection`).
  - **D4** (`scheduling/intent/recall_targets.py:anchors_from_attempts`) only affects live effective-due computation (`triage` §D4 classifies it as `idempotent_projection` on its own).
  - **Finding 17** (`attempts/grade_resolution.py`, `attempts/effective_observation.py`), if implemented as triage's recommended cap `min(certainty_value, c(posterior))`, changes `p0_effective_evidence_mass` by `0.0` (see Q5), so it triggers zero historical delta.
  - **D5** should not land in Landing 3 at all (see Q12).
  - Conversely, **Finding 1** (`lesson_weight`), **Finding 15** (`misconceptions` via `substrate/replay.py:483`), **Finding 19** (`attempt_surprise`), and **D3** (`router_outcomes` via `rebuild_orchestrator.py:622` calling `field/outcomes.py:fsrs_predicted_retrievability` $\to$ `scheduling/review_log.py:review_log_from_attempts`) **do** genuinely change `DERIVED` tables on rebuild.
  - **Change:** Keep two tags, but strip Landing 3 down to the genuinely rebuilt items (`1, 15, 19, D3`—plus `17` only if a real discount formula is adopted, and `7, 9` only if `learned_coupling` is already active on a vault). Move `16`, `D4`, cap-only `17`, and `22(d)` into Landing 4.

---

### Question 2 — AD coupling (Findings 7 and 9)

- **Verdict:** **Agree with a change** *(b: tagging logic is right with one caveat; Finding 9's fix is underspecified and mathematically overstated)*.
- **Reasoning:**
  - *Tagging rule:* Checked `adaptive_difficulty/relatedness.py:coupling_on` (line 404) and `adaptive_difficulty/model.py:Bank._regressed` / `Bank.virtual` (lines 404, 444). With `adaptive_difficulty.learned_coupling = false` (default), `load_structure` returns an empty `VaultStructure` (`relatedness.py:779`), so neither bug is reachable and an untagged landing before coupling is ever enabled preserves persisted meaning. **However**, if any vault *already* has `learned_coupling = true`, `ad_state` and `ad_attempt_trace` are `DERIVED` tables owned by the `adaptive_difficulty` replayer in `substrate/rebuild_orchestrator.py:207`. In that case, 7 and 9 alter rebuilt historical state and must go into **Landing 3 (`whole_vault_rebuild`)**, not Landing 4 (`idempotent_projection`) as triage recommends.
  - *Finding 7 fix:* Checked `adaptive_difficulty/model.py:Bank._regressed` (lines 399–415) vs `Bank.virtual` (lines 432–450) and `adaptive_difficulty/relatedness.py:VaultStructure._regression` (lines 743–755). When two partner LOs share facet `g`, `_regression` emits `regressors = ('F:g', 'F:g')` with `raw = (w1, w2)`. In `_regressed`, `q = raw^T S0_rr raw = (w1+w2)^2 S0_gg` and `einsum` sums `coef = (scale*w1, scale*w2)` to `scale*(w1+w2)`. In `Bank.virtual`, `coef_full[:, idx] = ...` overwrites index `g` with `scale*w2`. Both deduplicating/summing `raw` in `_regression` (preserving `total`) and replacing assignment with `np.add.at` in `Bank.virtual` produce identical algebra. **Do both:** deduplicate in `_regression` (eliminating duplicate rows/columns in `S0_rr`) and use `np.add.at` in `Bank.virtual` (defensive against any other `Structure`).
  - *Finding 9 fix:* Triage (§9, line 251) proposes *"keep a pair when it is in both sides' top three (or in either's)"*. **Union ("in either's top three") is wrong:** it violates `spec_adaptive_difficulty_v1.md` §5.10 safeguard 1 ("at most 3 coupled LOs per LO")—a hub LO named by 10 leaf LOs would acquire degree 10. **Mutual top-3 (intersection)** preserves symmetry and degree $\le 3$, but can drop valid couplings when an LO's top picks are crowded out by a hub. **Better alternative:** greedy symmetric $b$-matching—sort all symmetrized pairs `(L, M)` by `(-C_LM, min(L, M), max(L, M))` and keep a pair iff both endpoints currently have degree `< P.MAX_COUPLED` (3). It is deterministic, symmetric, respects degree $\le 3$, and retains more valid edges than mutual top-3.
- **What the recommendation misses:**
  1. **Symmetrizing `coupling()` does NOT make `Bank._regressed`'s prior correlation order-independent in general!** Checked `model.py:399-415`: suppose symmetric pair `(L, M)` has `C_{LM} = 1.0`, `L` owns facet `f`, and `M` owns two facets `g1, g2` (or `L` has two symmetric partners `M1, M2` with `C=1.0` each). Creating `f` first then `g1` gives `corr0(F:f, F:g1) = chi_C`; creating `g1, g2` first then `f` gives `q = 2V` (or `0.5V` with `raw=(0.5, 0.5)`) and `corr0(F:f, F:g1) = chi_C / sqrt(2)`. `test_09` passes only because it creates just two facets `f` and `g4` in isolation. Spec §5.10 should honestly record that lazy sequential regression is only order-independent for isolated 1-to-1 pairs, not general graphs.
  2. **Coupled simulation gates:** `sim/ad_gates.py` (`G-AD3-6`, `G-AD3-7`) must be re-run after fixing 7 and 9 (and after Landing 2 fixes `confidence_sequence`).
  3. **Multi-facet virtual projection mismatch** (see Section C.5).

---

### Question 3 — Runaway guard (Finding 10) *(already answered: no; built in Landing 1)*

- **Verdict:** **Agree** *(c: fine)*.
- **Reasoning:** Checked `router_objective/trace.py`, `router_objective/price.py`, `daily_plan/objective_chooser.py`, `docs/specs/spec_router_objective_v1.md` §8.6 (line 423), and `tests/test_modelling_findings_router.py:26-42`. RO4's soft-budget frame already places `stop_for_today` in every reversible non-contest support; keeping stop out of an IH2 contest preserves the IH2 invariant without adding a hard stop override. Conditioning `trace.explain`'s why-line on `stop_in_support` eliminates the false glass-box claim while `block_trace` continues to record `guard_crossed` on the trace for inspectability. No persisted meaning moved.

---

### Question 4 — Stop acceptance scope (Finding 11)

- **Verdict:** **Agree with a change** *(b: right scope decision, two implementation gaps to close)*.
- **Reasoning:** Checked `daily_plan/objective_inputs.py:177-192` (`_stop_accept`), `router_objective/stop_coin.py:227-245` (`_decision_stop_responses`), `router_objective/sessions.py:138-233`, and `router_objective/calibration_report.py:46`. Reading one per-`stop_decision_id` map fixes two live bugs in `_stop_accept`: (i) ignoring mobile v2 R2 acceptances (`kind='stop_response', end_reason='offered_stop_accepted'`, `sessions.py:208-233`), and (ii) double-counting repeated *Keep going* overrides on one standing stop. Excluding plan-complete ends with `stop_decision_id IS NULL` is right: finishing a plan with no stop offer is not evidence about how the learner responds to an offered stop, and cannot enter `stop_coin`'s $\kappa_0$ likelihood anyway.
- **What the recommendation misses:**
  1. **`created_at <= now` bound missing in `stop_coin.py` too:** Triage §11 notes adding `created_at <= now` for `_stop_accept`, which is necessary for historical replay. `stop_coin._decision_stop_responses(connection)` (and its callers `stop_coin.offers` and `stop_coin.handed_over`) currently has **no** `created_at <= now` filter either. Give the shared function `_decision_stop_responses(connection, *, through: str | None = None)` an optional upper timestamp bound so both `_stop_accept` and `stop_coin` are replay-safe.
  2. **Scope difference between `_decision_stop_responses` and `stop_coin.offers`:** `stop_coin.offers` (`stop_coin.py:281-285`) further restricts to `stop_decision_id` rows that exist in `router_objective_traces` with `chosen_ref == STOP`, whereas `_decision_stop_responses` counts any `session_receipts` row with a non-null `stop_decision_id` (including staged/fallback stops if any carry a `decision_ref`). The fix should explicitly decide and document whether `_stop_accept` counts all `stop_decision_id` offers or only objective-traced stops (counting all `stop_decision_id` offers is reasonable for the acceptance Beta since the learner still responded to an offered stop, and keeps more $n=1$ data).

---

### Question 5 — Bounded-trust clarifications (Finding 17)

- **Verdict:** **Disagree** *(a: the recommended cap is a mathematical no-op on certification mass and does not achieve its stated goal)*.
- **Reasoning (checked algebraically against `attempts/grade_resolution.py:1466-1488`, `attempts/effective_observation.py:142-170`, `substrate/canonical_projection.py:165-206`):**
  Let $c = c(\text{posterior}) = 1 - H(p)/\ln K$ and let $c_{\text{LCB}}$ be `shared_certainty_lcb`.
  - `EffectiveObservation.epistemic_factor` (`effective_observation.py:157`) computes $\min(1,\, c_{\text{LCB}} / c)$.
  - `p0_effective_evidence_mass` (`canonical_projection.py:205`) computes:
    $$m_{\text{P0}} = \text{effective\_mass} \cdot c = m_{\text{type}} \cdot \min\!\left(1,\, \frac{c_{\text{LCB}}}{c}\right) \cdot c = m_{\text{type}} \cdot \min(c,\, c_{\text{LCB}}).$$
  - Now compare triage's numerical example (`base` certainty $0.6958$, `trust = 0.5`):
    - **Agreeing clarification:** $c(\text{post}) = 0.8240$, `certainty_value` $= 0.5(0.8240) + 0.5(0.6958) = 0.7599 < 0.8240$. `epistemic_factor` $= 0.9222$; $m_{\text{P0}} = 0.7599\,m_{\text{type}}$.
    - **Disagreeing clarification (today):** $c(\text{post}) = 0.2941$, `certainty_value` $= 0.5(0.2941) + 0.5(0.6958) = 0.4950 > 0.2941$. `epistemic_factor` $= \min(1, 0.4950/0.2941) = 1.0$; $m_{\text{P0}} = 0.2941\,m_{\text{type}}$.
    - **Disagreeing clarification (under triage's recommended fix `min(certainty_value, c(post))`):** $c_{\text{LCB}} = \min(0.4950, 0.2941) = 0.2941$. `epistemic_factor` $= \min(1, 0.2941/0.2941) = \mathbf{1.0}$; $m_{\text{P0}} = \mathbf{0.2941\,m_{\text{type}}}$.
  - **Result:** Capping `shared_certainty_lcb` at `c(posterior)` produces the **exact same `epistemic_factor` (`1.0`) and the exact same certification mass (`0.2941 * m_type`)** as the buggy code! Triage's claim that *"Certification mass (Demonstrated credit) from disagreeing clarifications is overstated relative to agreeing ones"* is false for $m_{\text{P0}}$ (`0.2941` is already far below `0.7599` because $c(\text{post})$ dropped), and triage's claim that the cap makes *"a disagreeing clarification discounted at least as much as an agreeing one"* in `epistemic_factor` is also false (`1.0` vs `0.9222` is unchanged!).
- **Standard construction & better alternatives:**
  - The adjudication blend $p_{\text{adj}} = \tau\, p_{\text{target}} + (1 - \tau)\, p_{\text{base}}$ (`grade_resolution.py:1436-1447`) is **linear opinion pooling** (Genest & Zidek 1986).
  - *Alternative 1 (coherent ensemble propagation):* Propagate the base channel's Dirichlet draws $p_{\text{base}}^{(m)}$ through the same linear pool $p_{\text{adj}}^{(m)} = \tau p_{\text{target}} + (1-\tau) p_{\text{base}}^{(m)}$ and take $c_{\text{LCB}} = \min(c(p_{\text{adj}}), Q_q(\{c(p_{\text{adj}}^{(m)})\}))$. This guarantees $c_{\text{LCB}} \le c(p_{\text{adj}})$ by construction and matches the calibration channel's semantics (note: under the current thin heuristic prior where drawn channels are sharp, it yields $c_{\text{LCB}} = c(p_{\text{adj}})$, meaning the linear pool itself—not an extra factor—accounts for $\tau < 1$).
  - *Alternative 2 (explicit incomplete-authority mass discount, best if the owner wants $\tau < 1$ to discount mass even when agreeing and never reward disagreement):* Note that a convex blend $c_{\text{LCB}} = \tau \cdot c(p_{\text{adj}}) + (1 - \tau) \cdot \min(c_{\text{LCB,base}},\, c(p_{\text{adj}}))$ still evaluates to `1.0 * c(p_adj)` whenever $c_{\text{LCB,base}} \ge c(p_{\text{adj}})$. To genuinely discount epistemic authority whenever $\tau < 1$, use a **multiplicative factor** $c_{\text{LCB}} = c(p_{\text{adj}}) \cdot \left(\tau + (1 - \tau)\frac{c_{\text{LCB,base}}}{c(p_{\text{base}})}\right)$ (propagates the base channel's epistemic ratio cleanly) or, if learner clarifications themselves carry epistemic uncertainty below a human anchor, $c_{\text{LCB}} = \tau \cdot c(p_{\text{adj}})$ (`0.147` disagreeing vs `0.412` agreeing at $\tau = 0.5$).
  - *If the owner only wants the stored invariant `shared_certainty_lcb <= c(posterior)`* (so `test_17` passes and no direct reader sees an invalid LCB): use `min(certainty_value, c(posterior))` (or `c(posterior)`) on write, and **recognize that read-time certification mass does not change—so Landing 3's `whole_vault_rebuild` is NOT needed for Finding 17**.
- **What else it misses:** `grade_resolution.py:1483` also stores `certainty_discount = certainty_value` instead of `gc.certainty(posterior)` (see Section C.6). Both columns should be fixed together.

---

### Question 6 — Confidence sequence (Finding 8)

- **Verdict:** **Agree with a change** *(b: mathematically valid, but missing grid specification, root-finding details, and a tighter alternative for power)*.
- **Standard construction & validity:**
  - Named construction: **Two-sided normal-mixture confidence sequence** (Robbins 1970; Howard, Ramdas, McAuliffe & Sekhon 2021, *Ann. Stat.*, Prop. 6; Choe & Ramdas 2023) for bounded martingale-difference increments via Hoeffding's lemma.
  - Given predictable ranges $[a_i, b_i] \in \mathcal{F}_{i-1}$, half-ranges $h_i = (b_i - a_i)/2$, $S_n = \sum_{i=1}^n (X_i - \mu_i)$, and $V_n = \sum_{i=1}^n h_i^2$, for every fixed $\rho > 0$ the process
    $$\overline{M}_n(\rho) = \sqrt{\frac{\rho}{V_n + \rho}} \exp\!\left(\frac{S_n^2}{2(V_n + \rho)}\right)$$
    is a nonnegative supermartingale with $\overline{M}_0(\rho) = 1$. `monitoring.py:92` breaks this by choosing $\rho_n$ from the realized running mean $V_n / n$.
  - **Is a discrete mixture over a fixed $\rho$-grid a nonnegative supermartingale?** **Yes, strictly.** For any data-free grid $\{\rho_k\}_{k=1}^K$ and fixed weights $w_k \ge 0, \sum_k w_k = 1$,
    $$M_n^{\text{mix}} = \sum_{k=1}^K w_k \, \overline{M}_n(\rho_k)$$
    is a convex combination of nonnegative supermartingales starting at $1$, hence a nonnegative supermartingale itself. By Ville's inequality, $\mathbb{P}(\exists n \ge 1 : M_n^{\text{mix}} \ge 1/\alpha) \le \alpha$ holds **time-uniformly for every predictable range sequence**.
- **Required changes / details missed:**
  1. **No closed-form inversion:** Unlike single-$\rho$, $M_n^{\text{mix}}(|S_n|) = 1/\alpha$ requires 1D monotone root-finding (bisection or Newton on $\log M_n^{\text{mix}}(s) = -\log\alpha$, tightly bracketed by $[\min_k B_n(\rho_k, \alpha),\; \min_k B_n(\rho_k, \alpha w_k)]$). Because $s \mapsto \log M_n^{\text{mix}}(s)$ is strictly increasing and convex for $s \ge 0$, bisection converges to $10^{-12}$ in ~50 iterations with zero fragility.
  2. **Pre-register the exact grid across both caller scales:** `confidence_sequence` serves both tight log-loss differences ($h_i \approx 0.01$–$5.30$, $V_{200} \approx 0.02$–$5600$) and dose-report IPW contrasts ($h_i = 5.625$ at `dose_floor = 0.1`, $V_{200} \approx 6328$; higher if `dose_floor` drops). A fixed geometric grid such as $\rho_k = 10^{-3} \cdot 4^k$ for $k = 0, \dots, 11$ (12 points spanning $[10^{-3}, 4.2 \times 10^6]$, uniform weights $w_k = 1/12$) covers 9+ orders of magnitude of $V_n$ while widening the boundary by only ~10–15% relative to oracle $\rho^*$. (Howard et al.'s stitched union bound is slightly looser than summing the supermartingales directly; the discrete mixture is strictly tighter.)
  3. **Alternative to consider (and when it is better):** **Predictable-plug-in Empirical Bernstein CS** (Howard et al. 2021 §4) or **Hedged-Capital / Betting CS** (Waudby-Smith & Ramdas 2024, *JRSS-B*). Both remain strictly anytime-valid on bounded predictable ranges $[a_i, b_i]$, but replace the worst-case Hoeffding variance proxy $h_i^2$ with the empirical predictable variance $(X_i - \hat{\mu}_{i-1})^2$. This is **strictly better** whenever increments rarely hit their range endpoints—which holds for log-loss differences and *especially* for D1's IPW contrasts (see Q10).
  4. **Effect on already-reported results & gates:** `sim/ad_gates.py:g_ad3_9` (lines 285–332) requires `fire_when_worse >= 0.80` at 300 attempts for a 0.15-nat logit shift. The ~10–15% mixture penalty could move `G-AD3-9` power close to 0.80—check `G-AD3-9`, `G-AD3-7`, `G-AD3-8`, and `G-AD3-11` under the exact pre-registered grid before locking the amendment; if `G-AD3-9` drops below 0.80, switch to Empirical Bernstein rather than shrinking the grid on the result. Note also that `tests/test_modelling_findings_monitoring.py:test_08_the_vectorized_boundary_is_the_codes_boundary` pins the single-$\rho$ closed form and must be updated.

---

### Question 7 — Surprise history (Finding 19)

- **Verdict:** **Agree with a change** *(b: recomputing on rebuild is right, but three concrete hazards must be handled)*.
- **Reasoning:** Checked `attempts/surprise.py:91,126-155,196-201`, `diagnosis/signal_quantiles.py:67-68`, `router_objective/miss_cause.py:374-495`, `diagnosis/gate_score.py:222-274`, `diagnosis/gate_fit.py:60-102`, and `substrate/replay.py:408,460`. Recomputing `attempt_surprise.bayesian_surprise` during the evidence successor's `whole_vault_rebuild` keeps a single definition not only for `resolve_followup_thresholds` (`signal_quantiles.py`), as triage notes, but also for **`router_objective/miss_cause.py:surprise_reference`** (lines 462–476), which standardizes every miss's `bayesian_surprise` against the historical distribution of missed cold checks for SG1/SG2! Leaving past rows undrifted would make new attempts' smaller drifted KLs look systematically less surprising against inflated historical rows in *both* `signal_quantiles` and `miss_cause`.
- **What the recommendation misses (rebuild hazards):**
  1. **Internal inconsistency between `attempt_surprise.bayesian_surprise` and restored `attempt_surprise.gate_diagnostics_json`:** `substrate/replay.py:460` restores `gate_diagnostics_json` verbatim from before the rebuild (`rebuild_orchestrator.py:389`), and `gate_diagnostics_json` embeds `"bayesian_surprise"` (`diagnosis/followups.py:1354`) and `"subscores"` (`diagnosis/gate_score.py:231`). After the rebuild:
     - `attempt_surprise.bayesian_surprise` holds the **new drifted KL** (read by `signal_quantiles.py` and `miss_cause.py`),
     - `gate_diagnostics_json["bayesian_surprise"]` still holds the **old undrifted KL** (read by `diagnosis/gate_fit.py:69` via `subscores_from_diagnostics`).
     Preserving `gate_diagnostics_json` is right for auditing what the live gate actually saw when it fired, **but** `learnloop fit`'s `followup_gate` fitter will train on mixed definitions across the tag boundary, and any inspector comparing the column to the diagnostics JSON will see two different numbers on every post-gap historical attempt. Document this explicitly (and check `shadow_rebuild.py`—its `surprise` spec compares `bayesian_surprise` separately from `GATE_RECORD_COLUMNS`).
  2. **Do NOT change `posterior_delta["P_before"]`:** `attempts/surprise.py:199` writes `"P_before": prior.logit_variance`, which `learner/lesson_weight.py:644` reads for pre-facts trajectory reconstruction. Use `predicted_logit_variance(prior, observation, config.mastery)` **only** for `bayesian_surprise` (line 150) and the IRT-off `predictive_variance` (line 128)—leave `posterior_delta["P_before"]` as `prior.logit_variance`.
  3. **Router SG1/SG2 effect:** Because `miss_cause.py:ledger_mark` (line 452) and `surprise_reference` read `attempt_surprise`, recomputing `bayesian_surprise` moves SG1/SG2 slip-vs-gap z-scores on the first router decision after the rebuild; note this in the shadow rebuild checklist.

---

### Question 8 — History report slopes (Finding 22c)

- **Verdict:** **Agree with a change** *(b: first-attempt split is right, but the same loop has a second pooling/double-counting bug)*.
- **Reasoning:** Checked `adaptive_difficulty/scoring.py:283-343` and `docs/specs/spec_router_objective_v1.md` §6.4. Every other table in `history_report` (`comparisons`, `ladder`, `calibration`) separates `first_attempt` and `repeats`, with `first_attempt` primary (AD spec D17). Filtering `calibration_slopes` to `first_attempt` (or reporting both `first_attempt` and `repeats` as the other three tables do) is cleaner and avoids mixing dependent repeat attempts into the logistic calibration fit.
- **What the recommendation misses (verified bug in `scoring.py:333-342`):** Look at `scoring.py:334-342`:
  ```python
  receipts = {str(r["id"]): r for r in view.forecast_receipts(connection, kind="item_unassisted_success")
              if str(r.get("forecaster", "")).startswith("llm_history_v1:")}
  ```
  `versions` groups only by `f"{found.get('model')}|{found.get('prompt')}"`, **ignoring which rung (`H0`, `H1`, `H2`, `H3`) emitted the forecast**. Because every drawn presentation logs **two** `llm_history_v1:*` receipts (`anchor_rung` and `drawn_rung`, lines 362–363) sharing the same `model|prompt`, every drawn presentation's binary outcome $y$ enters `_map_fit` **twice** (once with `H3`'s probability, once with a lower rung's probability)! That pools differently-informed forecasters into one slope and understates Laplace `intercept_sd` / `slope_sd`.
  - **Change:** Filter `versions` to `row["forecaster"] == HISTORY_SUBJECT` (`llm_history_v1:H3`)—or key by `(forecaster, model|prompt)`—in addition to splitting by `first_attempt` (and optionally `repeats`).

---

### Question 9 — Probe admission gate (Finding 22d)

- **Verdict:** **Agree with a change** *(b: valid, with three concrete refinements)*.
- **Reasoning:** Checked `diagnosis/probe_families.py:59-62, 407-461, 823-1475, 1521-1615` and `diagnosis/probe_instance_generation.py:1445-1522`.
  - Every live consumer (`instrument_expected_information_gain`, `instrument_observation_likelihoods`, `instrument_predictive_information_gain`, `voi_stopping`, `voi_forecasting`, `probe_evidence`, `probe_episodes`) reads `instrument_conditionals(instrument)`.
  - Under `grader_channel_matrix` (symmetric confusion with reliability $r$ over alphabet size $K$), each composed row is an exact affine shrinkage of the authored row:
    $$q_h(o) = \frac{1 - r}{K - 1} + \left(r - \frac{1 - r}{K - 1}\right) p_h(o),$$
    so pairwise total variation scales by exactly $\alpha(r, K) = r - \frac{1 - r}{K - 1}$ (`0.88` for `diagnostic_microprobe_v1` at $K=6$; `0.875` at $K=5$; `0.76` for `diagnostic_longform_v1` at $K=6$).
  - Checked all 9 built-in default cards (`FAMILY_DEFAULT_ROWS` in `probe_families.py:823-1467`): all 9 still clear `minimum_pair_separation = 0.25` after composition, with `PREDICTION_DEFAULT_ROWS` (`unfamiliar` vs `other_or_unknown`) tightest at `0.2555` (`0.2904 * 0.88`), and `DERIVATION_DEFAULT_ROWS` / `EXTENDED_CASE_DEFAULT_ROWS` at `0.2833` / `0.2794` (`0.76` factor).
- **What the recommendation misses:**
  1. **Stage 3 (reverse matching, `probe_families.py:1584-1587`) also reads `instrument.rows`:** Under today's symmetric channel ($r > 1/K$), the affine map is strictly increasing so $\arg\max_h q_h(o) = \arg\max_h p_h(o)$ is invariant—no live difference today, **but** switching both Stage 2 and Stage 3 to `conditionals = instrument_conditionals(instrument)` prevents silent divergence if an asymmetric calibrated channel is ever introduced.
  2. **Do not mint a separate Landing 6 / third tag:** `run_family_admission_gate` is only called during offline card admission (`probe_instance_generation.py:1520`) and changes no historical derived state. Fold it into Landing 4 (`idempotent_projection`).
  3. **Priority note:** Note that while `G3-4` (causal-probe cards mapping all locked hypotheses to `other_or_unknown`, `refactor-bug-ledger.md`) remains open, 22(d) is strictly a hygiene fix, not a rescue of causal probe informativeness.

---

### Question 10 — The dose report's sequence (D1)

- **Verdict:** **Agree with a change** *(b: predictable range `(-1/p_none, 1/p_v)` is mathematically required and belongs in Q6's amendment, but triage's premise about constant $\rho$ is wrong and Hoeffding ranges starve statistical power at $n=1$)*.
- **Standard construction & validity:**
  - `dose_report.py:offer_effect` forms Horvitz–Thompson (IPW) contrasts $Z_i = \frac{\mathbf{1}[A_i=v]}{p_{i,v}} Y_i - \frac{\mathbf{1}[A_i=\text{none}]}{p_{i,\text{none}}} Y_i$ with $Y_i \in [0, 1]$ and $\mathbb{E}[Z_i \mid \mathcal{F}_{i-1}] = \Delta_i$.
  - Because $A_i$ is drawn *at* step $i$, conditioning the Hoeffding range on $A_i$ violates $\mathcal{F}_{i-1}$-measurability (and breaks the martingale-difference centering $\mathbb{E}[Z_i \mid \mathcal{F}_{i-1}, A_i=v] = \mathbb{E}[Y_i(v)]/p_{i,v} \neq \Delta_i$). The true predictable range known before step $i$ is $[-1/p_{i,\text{none}},\, 1/p_{i,v}]$ on every row. Passing that range into Q6's fixed-$\rho$-mixture normal-mixture supermartingale restores **exact anytime-valid coverage**.
- **What the recommendation misses:**
  1. **False premise that the range is constant (and thus fixes $\rho$):** Triage (§D1 line 650, Q10 line 878) says *"it is then constant, which also fixes $\rho$ for this caller"*. Checked `adaptive_difficulty/dose_report.py:164-171` and `spec_adaptive_difficulty_v1.md` D21: propensities vary whenever a section has 2 vs 3 feasible variants (`p_none = 0.9` vs `0.8`), or when the owner changes `dose_floor` or adopts a base dose policy. D1 genuinely relies on Q6's data-free $\rho$ mixture—not on constant ranges.
  2. **Severe power loss under Hoeffding ranges—better alternative:** At default propensities $(0.8, 0.1, 0.1)$, the predictable Hoeffding variance proxy is $h^2 = ((10 + 1.25)/2)^2 = 31.64$, which is **3.5–4.7× larger** than the actual variance of $Z_i$ ($\mathbb{E}[Z_i^2] = 6.75$ at $Y \sim \text{Bernoulli}(0.6)$, or $9.0$ at $0.8$). At $n = 200$, the Hoeffding normal-mixture half-width is $\approx 1.21 > 1.0$, making it **mathematically impossible** to exclude 0 even for a maximal effect $\Delta = +1.0$! Even at $n = 1000$, the half-width is $\approx 0.56$.
     - **Better alternative (for $n=1$ sparse data):** Use a **predictable-plug-in Empirical Bernstein CS** (Howard et al. 2021 §4) or **Hedged-Capital / Betting CS** (Waudby-Smith & Ramdas 2024, *JRSS-B*) on $[-1/p_{i,\text{none}}, 1/p_{i,v}]$, optionally with **AIPW / control-variate centering** using the pre-draw `draw["forecast_p"]` already stored in `report.py:449`. That keeps strict anytime validity while tracking the actual variance ($\sim 6.75$, or even smaller after centering) instead of $31.64$, reducing sample-size requirements by ~3–4×.
  3. **Unmentioned filtration / selection hazards in `offer_effect`:** `offer_effect` skips pending draws (`row.outcome is None`, `dose_report.py:181`) while iterating in draw-creation order (`report.py:421`). Under continuous monitoring, an earlier draw whose cold outcome matures *after* a later draw is spliced retroactively into the prefix (violating sequential filtration order unless ordered by maturation time), and if an extra offer changes whether/when a learner returns to a cold check, complete-case IPW is selection-biased.
  4. **Effect on already-reported results:** `sim/ad_gates.py:g_ad3_11` (`confounding`, lines 248–264) only checks `labelled_tested <= 0.05` and `ci_covers_zero` (no power check on `offer_effect`), so `G-AD3-11` will still pass (near 0%), even though Hoeffding ranges make the `"tested by randomized offers"` badge practically unreachable at $n=1$.
  5. **Zero-curve sign bug in `dose_report.label`** (see Section C.7).

---

### Question 11 — The router weight's variance (D2)

- **Verdict:** **Disagree** *(a: the recommended Normal prior + $t_{G-1}$ likelihood has a severe Bayesian tail-conflict flaw that freezes $w$ at the prior under genuine effects, and still collapses at $G=2$ for small $|\bar{D}|$)*.
- **Standard construction & mathematical analysis (checked against `router_objective/weight.py:141-179`, `spec_router_objective_v1.md` §8.7, and `tests/test_modelling_findings_router.py:103-141`):**
  - The current code plugs the **CR0 cluster-robust variance estimator** (Liang & Zeger 1986) over $G$ 28-day bins into a Normal-Normal conjugate update as if $\hat{V}$ were known.
  - Triage recommends multiplying the Normal prior $\Delta \sim \mathcal{N}(m_0, s_0^2)$ ($m_0 = 0.0115, s_0 = 0.01$) by a **Student-$t_{G-1}$ likelihood** centered at $\bar{D}$ with scale $\sqrt{\hat{V}_{\text{CR1}}}$, where $\hat{V}_{\text{CR1}} = \frac{G}{G-1}\hat{V}_{\text{CR0}}$. For equal-sized independent Normal bins $B_g \stackrel{\text{iid}}{\sim} \mathcal{N}(\Delta, \sigma_B^2)$, this is the exact marginal posterior under an **improper Jeffreys scale prior** $p(\sigma_B^2) \propto 1/\sigma_B^2$ independent of $\Delta$.
  - **Why this recommendation is wrong (three distinct failures):**
    1. **Bayesian outlier rejection by the lighter-tailed prior (Dawid 1973; O'Hagan 1979):** When a Gaussian prior $\mathcal{N}(m_0, s_0^2)$ meets a heavier-tailed Student-$t_{G-1}$ likelihood, the **lighter-tailed distribution wins** whenever $|\bar{D} - m_0| \gg s_0$—here, the *prior* rejects the *data* as an outlier!
       - *Checked example 1 (strong real effect, $G=10$ bins $\approx 10$ months):* Suppose the numeric policy beats the LLM by $\Delta = -0.10$, and after $G=10$ bins we observe $\bar{D} = -0.10$ with $\sqrt{\hat{V}_{\text{CR1}}} = 0.02$ (a **5-sigma** signal). At the prior mode $\Delta = 0.0115$, the $t_9$ likelihood is $(1 + (0.1115/0.02)^2 / 9)^{-5} = 5.7 \times 10^{-4}$ (integrated prior-mode mass $\sim 5.7 \times 10^{-4}$). At the data mode $\Delta = -0.10$, the Normal prior density is $\mathcal{N}(-0.10; 0.0115, 0.01^2) \approx 4.0 \times 10^{-26}$ (integrated data-mode mass $\sim 2 \times 10^{-27}$). **The posterior stays completely frozen at $w = 0.80$ despite 10 months of 5-sigma evidence!**
       - *Checked example 2 (modest real effect, $G=5$ bins):* Even for $\bar{D} = -0.04, \sqrt{\hat{V}_{\text{CR1}}} = 0.01$ (4-sigma at $df=4$), prior-mode mass ($\approx 6.2 \times 10^{-3}$) beats data-mode mass ($\approx 1.7 \times 10^{-6}$) by **3,600×**, leaving $w$ stuck near `0.80`.
       - This is why `test_d2_what_each_amendment_does_in_the_null_simulation` achieved `0.0%` at $R = 1000$: at $R = 1000$, $\text{sd}(\bar{D}) = 31.6\,s_0$, so the tight Normal prior simply rejected almost every sample mean as an outlier.
    2. **Still collapses at $G=2$ when $|\bar{D}|$ is within $\sim 1$–$2.5\,s_0$ of $m_0$ and $\hat{V}_{\text{CR1}} \to 0$ (masked by the test's fixed grid):** As $v = \hat{V}_{\text{CR1}} \to 0$ at $G=2$ ($df=1$, Cauchy), the data-spike integral near $\Delta = \bar{D}$ scales as $\pi(\bar{D}) \cdot \pi\sqrt{v}$, while the prior-mode integral scales as $v / (\bar{D} - m_0)^2$. Their ratio blows up as $1/\sqrt{v} \to \infty$! For example, at $\bar{D} = -0.02$ and $\sqrt{v} = 10^{-6}$, exact integration puts ~1,000× more mass on the data spike than on the prior, slamming $w \to 0.10$. The fixed grid `_GRID = np.linspace(-0.2, 0.2, 4001)` (`test_modelling_findings_router.py:108`, spacing $10^{-4}$) hides this by undersampling narrow spikes (and is numerically unsafe in production).
    3. **Unequal bin sizes:** In an $n=1$ vault, 28-day bins carry uneven decision counts $n_g$. CR1's $G/(G-1)$ assumes balanced clusters; under skewed counts like $(100, 1, 1, 1, 1)$, Bell–McCaffrey / Pustejovsky–Tipton CR2 Satterthwaite effective degrees of freedom are far below $G - 1$.
- **Better alternatives (and when each is best):**
  - **Recommended fix — Empirical-Bayes variance shrinkage / floor toward the within-sample variance $\hat{V}_{\text{iid}}$ + effective-bin minimum:** `weight.posterior` receives every individual score $D_1, \dots, D_n$, so we directly observe the i.i.d. variance of the mean $\hat{V}_{\text{iid}} = \frac{1}{n(n-1)}\sum_{i=1}^n (D_i - \bar{D})^2$, which has $n - 1$ degrees of freedom and never collapses to $10^{-12}$ when per-decision noise is large. The only reason for 28-day binning is positive within-window correlation (overlapping 14-day windows), which inflates the true variance above $\hat{V}_{\text{iid}}$. Therefore:
    $$\hat{V} = \max\!\left(\hat{V}_{\text{CR1}},\; \hat{V}_{\text{iid}}\right) \quad \text{or Bayesian scaled-Inv-}\chi^2\text{ shrinkage} \quad \hat{V}_{\text{shrunk}} = \frac{\nu_0 \hat{V}_{\text{iid}} + (G - 1)\hat{V}_{\text{CR1}}}{\nu_0 + G - 1}$$
    (with e.g. $\nu_0 = 4$ prior df, floored at $\hat{V}_{\text{iid}}$) inside the Normal update, combined with an effective-bin gate $G_{\text{eff}} = \frac{(\sum n_g)^2}{\sum n_g^2} \ge 4$ (or $G \ge 5$).
    - *Why this is strictly better:* (i) At $G=2$ with noisy individual scores ($R=1000$), $\hat{V} \ge \hat{V}_{\text{iid}} \approx 1000\,s_0^2$ immediately prevents collapse; (ii) it stays conjugate Normal-Normal, so a real 4–5-sigma signal moves $w$ cleanly instead of triggering O'Hagan prior-outlier rejection; (iii) $G_{\text{eff}}$ handles unbalanced bins honestly; (iv) it needs no fragile numerical grid.
  - *Alternative if heavy-tailed unknown-variance inference is still wanted:* Pair a proper Inverse-Gamma prior on $\sigma_B^2$ centered at $\hat{V}_{\text{iid}}$ with a **$t$-prior on $\Delta$** whose tails are at least as heavy as the likelihood (avoiding Dawid/O'Hagan prior dominance), integrated via adaptive quadrature (as `stop_coin.py:fit_return_slope` already does).
  - *Alternative for higher efficiency:* A Bartlett / Newey–West HAC or exact $B$-day ($m$-dependent) overlapping-window variance estimator (floored at $\hat{V}_{\text{iid}}$), since windows only overlap within $B = 14$ days (`spec_router_objective_v1.md` §8.7).

---

### Question 12 — Deterministic grades and the channel (D5)

- **Verdict:** **Disagree** *(a: exempting deterministic option-letter grades in Landing 3—before NEW-5 settles the certification bar—creates an inverted certification standard worse than the docstring bug)*.
- **Reasoning (checked in `attempts/attempts.py:867-909, 1204, 3162`, `attempts/grading.py:297-351`, `attempts/grade_resolution.py:218-380, 671-738`, `substrate/canonical_projection.py:165-206, 777-805`, `goals/certification.py:3-7`, and `tests/goldens/effective_defaults.toml:440-478`):**
  - *Statistical distinction:* Grader channel reliability $P(G \mid Z)$ and item-format guessing $P(Z \mid \theta)$ are separate constructs. For a deterministic option-letter string comparison (`grading.py:deterministic_recognition_grade`), grader confusion is indeed zero ($P(G=g \mid Z=z) = \mathbf{1}[g=z]$, certainty $1.0$). Applying the heuristic `0.92` LLM confusion matrix to `"C" == "C"` is conceptually wrong and contradicts three docstrings/CHANGELOG entries.
  - *Why adopting the exemption now is dangerous:* `_try_deterministic_grade` fires **only** on `practice_mode in ("recognition", "multiple_choice")` (`grading.py:315`). Yet `substrate/canonical_projection.py` applies **no practice-mode discount and no guessing adjustment** (`evidence.item_coverage_by_practice_mode.multiple_choice = 0.45` in `effective_defaults.toml:475` feeds the Mastery EKF only, not certification!), and an `independent_attempt` carries `evidence_mass = 1.0`.
  - Consequently, exempting deterministic grades today while `DEMONSTRATED_CREDIT = 1.0` (`goals/certification.py:3`) means **a single lucky 1-in-4 multiple-choice guess banks `1.0` credit and certifies a facet as `Demonstrated` in 1 attempt**, whereas a clean cold AI-graded constructed-response proof banks `0.696` and still requires **2 independent surfaces** (or 3 repeats)! That directly violates the owner's "evidence, not mastery" principle and reproduces the exact inverted-authority problem the earlier assessment warned about.
- **What else the recommendation misses:**
  1. **`dont_know` also writes `grading_source = "deterministic"` (`attempts.py:1204, 3162`)** and has `evidence.attempt_types.dont_know.evidence_mass = 0.7` (`effective_defaults.toml:442`), not `0.0`. A global `grading_source == "deterministic"` exemption will increase negative Beta mass on every historical `dont_know` attempt by **+44%** (`0.487` $\to$ `0.700`) during the rebuild. (Semantically defensible, since there is no grading error on `dont_know`, but unmentioned and must be shadowed.)
  2. **Two resolution sites + FK integrity:** Both `grade_resolution.py:read_grade` (line 218) and `grade_resolution.py:response_certainty_lcb` (line 671) resolve through `gc.resolve_calibration_model`, and `grade_interpretations.calibration_model_id` is a foreign-key column—a point deterministic channel needs a seeded deterministic calibration-model row (not a bare bypass) so replay (`_replay_grade`, lines 582–637) and audit lineage stay intact.
  3. **Plan mismatch:** Triage Q12 says *"exempt them, decided together with NEW-5's bar"*, yet places D5 into Landing 3 immediately while NEW-5 is outside Landings 2–6.
- **Better approach:** Remove D5 from Landing 3. Either (i) **defer D5 to a dedicated NEW-5 stage** that simultaneously sets an explicit certification bar (e.g., $\ge 2$ independent surface groups in `goals/certification.py` and/or a recognition/MC mass cap in `canonical_projection.py`) and gives deterministic grades a proper seeded identity channel, or (ii) **fix the three docstrings/CHANGELOG now** (DOC-only, no tag) until NEW-5 is designed.

---

### Question 13 — Prefetch propensities (D6)

- **Verdict:** **Disagree** *(b: counting the deciding draw is mathematically valid and fixes the divide-by-zero bug, but exact 1D quadrature is strictly better in every respect)*.
- **Standard construction & mathematical analysis (checked in `figures/prefetch_model.py:569-593`):**
  Let $A = \mathbf{1}[\text{EU}_0 > 0] \sim \text{Bernoulli}(p)$ be the deciding draw and $K \sim \text{Binomial}(M, p)$ be the build count among $M = 64$ independent extra draws.
  - *Current code ($\hat{p} = K / 64$):* Allows $A = 1, K = 0 \implies \hat{p} = 0$, giving $A/\hat{p} = \infty$ (breaks IPS).
  - *Recommended fix ($\hat{p} = (K + A) / 65$, pooled/exchangeable-sample Monte Carlo propensity; deciding by the first of 64 draws is identical with $N = 64$ instead of $65$):*
    - Strictly in $[1/65, 1]$ when $A=1$ and $[0, 64/65]$ when $A=0$.
    - Unconditionally unbiased ($\mathbb{E}[\hat{p}] = p$), conditionally biased ($\mathbb{E}[\hat{p} \mid A=1] = (64p + 1)/65 > p$).
    - **Exact IPS expectation (inverse-binomial identity):**
      $$\mathbb{E}\!\left[\frac{A}{\hat{p}}\right] = p \sum_{k=0}^{64} \frac{65}{k+1} \binom{64}{k} p^k (1-p)^{64-k} = 1 - (1 - p)^{65}, \qquad \mathbb{E}\!\left[\frac{1 - A}{1 - \hat{p}}\right] = 1 - p^{65}.$$
      So the recommendation IS valid for finite IPS and nearly unbiased for moderate $p$ (e.g., $0.11\%$ bias at $p = 0.10$), **but incurs substantial downward bias for rare builds** (at $p = 0.01$, $1 - 0.99^{65} = 0.48$, a **52% attenuation**, and Monte Carlo standard error up to $0.5/\sqrt{65} \approx 0.062$). (If keeping Monte Carlo, **Haldane's 1945 negative-binomial / geometric estimator**—draw until action $A$ recurs, weight $= T$ draws—is the standard *exact* unbiased estimator of $1/p$, at variable draw cost.)
- **Strictly better alternative — exact 1D numerical quadrature:**
  Inspect `prefetch_model.py:569-578` (`Model._draw`):
  - If `not self.blocked_minutes`: `cost = 0.0` and `p_open * wait > 0` always, so **$p = 1.0$ identically** (today the code wastes 64 Cholesky draws to compute `1.0`).
  - If `self.blocked_minutes > 0`: conditional on pooling-grid point $g \in \{1,\dots,25\}$ (weight $w_g$), $\eta_{\text{open}} \mid g \sim \mathcal{N}(m_g, v_g)$ is a **1D Gaussian** ($m_g = h^\top \mu_g$, $v_g = h^\top \Sigma_g h + \mathbf{1}[\text{unseen}]\sigma_g^2$) independent of $\eta_{\text{pause}} \sim \mathcal{N}(m_p, v_p)$ ($m_p = [1, z]^\top \mu_p$, $v_p = [1, z]^\top \Sigma_p [1, z]$). Because $\sigma(\cdot)$ is strictly increasing:
    $$p = \mathbb{P}\!\left(\sigma(\eta_{\text{open}}) W > \sigma(\eta_{\text{pause}}) B\right) = \sum_{g=1}^{25} w_g \, \mathbb{E}_{\eta_{\text{pause}}}\!\left[\mathbf{1}\!\left\{\frac{B}{W}\sigma(\eta_{\text{pause}}) < 1\right\} \Phi\!\left(\frac{m_g - \text{logit}\!\left(\frac{B}{W}\sigma(\eta_{\text{pause}})\right)}{\sqrt{v_g}}\right)\right].$$
  - Evaluating this 1D expectation numerically (Gauss–Hermite quadrature from `learnloop.adf_numeric`, already imported in `prefetch_model.py`, or split/truncated quadrature on $(-\infty, \text{logit}(W/B))$ when $W < B$) yields the **exact propensity $p \in (0, 1)$**: zero Monte Carlo noise, zero $(1-p)^{65}$ rare-arm IPS bias, **faster** than 64 multivariate Cholesky draws, eliminates the `POSTERIOR_DRAWS = 64` approximation knob, and **leaves every seen-source deciding Thompson draw untouched**.
- **Interaction with Observation 20:** `tests/test_modelling_findings_prefetch.py:29-34` asserts `posterior.features("plan", "b", 0.5)` against `posterior.means` / `posterior.covs` directly. Implementing Observation 20 by appending one trailing unseen-source prior coordinate `(mean=0, var=sigma^2)` to each grid point in `OpenPosterior` satisfies `test_20`, fixes `Model._draw` automatically, and feeds the exact quadrature propensity cleanly.

---

## B. Review of the Landing Plan (Landings 2–6)

### Assessment of grouping, order, and hazards

1. **Order between Landing 2 (Monitoring) and Landing 5 (AD coupling) is right—and essential.** Landing 2 (`8, D1`) has no persisted meaning and no tag, and must precede Landing 5 (`7, 9`) so that re-running AD's coupled gates (`G-AD3-6`, `G-AD3-7`) after fixing 7 and 9 evaluates them under the valid data-free confidence sequence rather than the broken data-tuned $\rho$.
2. **Landing 3 (`whole_vault_rebuild`) is currently overloaded with non-rebuild and premature items:**
   - **Move `16` (plus `_normalize`, Section C.1) out of Landing 3 into Landing 4:** `16` changes `SCREEN_VERSION`, tutor span withholding, and reveal debits on future events only (`idempotent_projection`). Keeping it in Landing 3 mixes a live-serve screen version change (with its mid-flight commitment-to-screen hazard) into the historical rebuild blast radius for no benefit.
   - **Move `D4` out of Landing 3 into Landing 4:** `D4` (`recall_targets.anchors_from_attempts`) only affects live effective-due scheduling (`idempotent_projection`), not any derived table rebuilt by `whole_vault_rebuild`. (D3 and D4 can still share a variant-request predicate helper without forcing D4 into the rebuild tag.)
   - **Move `17` out of Landing 3 unless a real mass-changing trust discount is chosen:** As shown in Q5, triage's cap-only fix changes historical certification mass by `0.0`.
   - **Remove `D5` from Landing 3:** Defer to a NEW-5 certification-bar successor (or settle as DOC-only now) to avoid certifying a facet on a single lucky 1-in-4 MC guess (Q12).
   - **What genuinely belongs in Landing 3 (`whole_vault_rebuild`):** **`1`** (`lesson_weight`), **`15`** (`misconceptions`), **`19`** (`attempt_surprise`), and **`D3`** (`review_log` $\to$ `router_outcomes`, including the K5-8 `last_seen` clock fix in Section C.3). That cuts Landing 3's shadow-rebuild surface nearly in half and makes every item in Landing 3 a true historical-projection fix.
3. **Order / tag hazard in Landing 5 (`7, 9`):** Triage says *"untagged if no vault can have `learned_coupling` on, else folded into landing 4's tag"*. **That fallback is wrong:** if any vault already has `learned_coupling = true`, `ad_state` and `ad_attempt_trace` are `DERIVED` tables (`rebuild_orchestrator.py:207`), so 7 and 9 would need a **`whole_vault_rebuild` (Landing 3)**, not Landing 4 (`idempotent_projection`).
4. **Landing 6 (`22d`) does not merit a separate landing or tag:** If approved (Q9), fold `22(d)` directly into Landing 4 (`idempotent_projection`).
5. **Housekeeping / golden-file order hazard (`21`, `effective_defaults.toml`):** Landing 1 moved `21` (`diagnosis.hybrid_keep`) out because it drops a line from `tests/goldens/effective_defaults.toml`. Since every tagged landing also moves `effective_defaults.toml` (the `algorithm_version` line), retire (or wire) `hybrid_keep` once cleanly before Landing 3 or alongside Landing 4 rather than churning the golden across extra PRs.
6. **Two tags vs. one tag:** **Two tags (`whole_vault_rebuild` first, then `idempotent_projection`) is strictly better than one** *once Landing 3 is trimmed as above*:
   - Tag 1 (`whole_vault_rebuild`) has a clean, inspectable shadow-rebuild diff covering four well-scoped derived families (`lesson_weight`, `misconceptions`, `attempt_surprise`, `router_outcomes`).
   - Tag 2 (`idempotent_projection`) groups every live-decision and serve-time fix (`11, 14` + `required_capabilities_for_facet`, `16` + `_normalize`, `17` if cap-only, `20, D2, D4, D6, 22d`) with zero historical replay risk, and runs its router golden trace updates on top of Tag 1's corrected `attempt_surprise` and `lesson_weight` state.

### Recommended simpler 4-landing plan

1. **Landing 2 (Monitoring, untagged + AD23 amendment):** `8`, `D1` (plus `dose_report.label` zero-sign fix, C.7) $\to$ re-run AD gates.
2. **Landing 3 (Evidence successor, Tag A, `whole_vault_rebuild`):** `1`, `15`, `19`, `D3` (with C.3 `last_seen` fix); plus `17` *only* if adopting a mass-changing trust discount; plus `7, 9` *only* if any vault already has `learned_coupling` on. Shadow rebuild first.
3. **Landing 4 (Decision & serving successor, Tag B, `idempotent_projection`):** `11` (with C.8 `through` bound), `14` (with C.4 `required_capabilities_for_facet`), `16` (with C.1 `_normalize` fix), `17` (if cap-only, with C.6 `certainty_discount`), `20`, `D2` (revised variance shrinkage/floor + §8.7 amendment), `D4`, `D6` (exact 1D quadrature propensity), `22(d)` (Stages 2 & 3). *(Plus `22(c)` + C.2 `HISTORY_SUBJECT` filter and `21` golden cleanup if not landed separately.)*
4. **Landing 5 (AD coupling, untagged if off everywhere):** `7`, `9` (greedy b-matching / mutual top-3; plus C.5 note/fix) $\to$ re-run coupled AD gates.
- **Deferred out of this stage:** `D5` (bundled with NEW-5's explicit certification bar, or docstrings fixed now as DOC-only).

---

## C. Defects Missed Entirely (Verified in Code Near Each Finding)

Every item below was verified directly by reading `src/learnloop/`.

1. **`_normalize` does not collapse whitespace, breaking `states_key` and `answer_leak_overlap` on punctuation/spacing differences (near Finding 16).**
   - *Where:* `src/learnloop/tutor/tutor_qa.py: _normalize` (line 1900), called by `answer_leak_overlap` (lines 1703–1708) and `states_key` (lines 1772–1775).
   - *How checked:* Read `tutor_qa.py` lines 1686–1798 and 1900–1901.
   - *Defect:* `_normalize` runs `re.sub(r"[^a-z0-9 ]+", " ", text.lower()).strip()`. Any punctuation adjacent to a space (e.g., `", "`, `": "`) becomes **two spaces** (`"true, false, false"` $\to$ `"true  false  false"`), so `expected_norm in answer_norm` fails even when the normalized key is $\ge 12$ characters! This is in fact why `test_16_a_span_that_states_a_short_repeated_token_key_leaks_it` missed `"True False False"` (16 chars $\ge 12$) on line 1707 before even reaching the list/set token mismatch. Fixing Finding 16 alone leaves `states_key` (the `mvp-0.86` exact-key floor) and `answer_leak_overlap`'s substring check broken for every long key whose text has differing punctuation or whitespace. Fix: `" ".join(re.sub(r"[^a-z0-9]+", " ", text.lower()).split())`.

2. **`history_report`'s `calibration_slopes` pools all `llm_history_v1:*` rungs and double-counts every drawn presentation (near Finding 22c).**
   - *Where:* `src/learnloop/adaptive_difficulty/scoring.py: history_report` (lines 333–342).
   - *How checked:* Read `scoring.py` lines 283–371.
   - *Defect:* The `versions` loop collects every scored row whose receipt forecaster starts with `"llm_history_v1:"` and buckets it only by `model|prompt`. Because each drawn presentation logs both `anchor_rung` (`H3`) and `drawn_rung` (`H0`/`H1`/`H2`) under the same `model|prompt`, the same presentation's outcome $y$ enters `_map_fit` twice across differently-informed rungs, distorting the calibration slope and understating its Laplace standard errors.

3. **`review_log_from_attempts` advances `last_seen` on K5-8 variant requests and sets `first_review` on non-review attempts (near D3).**
   - *Where:* `src/learnloop/scheduling/review_log.py: review_log_from_attempts` (lines 109–123); compared against `src/learnloop/attempts/attempts.py: _fsrs_review` (lines 5139–5155) and `src/learnloop/attempts/replay_reading.py: withholds_review_as_variant_request` (lines 108–121).
   - *How checked:* Read all three functions in full.
   - *Defect:* (a) `review_log_from_attempts` unconditionally sets `last_seen[item.id] = observed_at` (line 122). While held, primed, and diagnostic attempts do advance `last_attempt_at` in live serving, a K5-8 variant request (from `mvp-0.61`) deliberately leaves `last_attempt_at` untouched. Setting only `applies_review = False` for variant requests (as triage §D3 describes) will still reset `elapsed_days` on the following review. (b) Line 118 sets `first_review = (previous is None)` before checking `applies_review`, so if an item's first attempt is unreviewed (`applies_review = False`), it is marked `first_review = True` while the first actual FSRS review is marked `first_review = False`.

4. **`required_capabilities_for_facet` ignores `CONTRACT_MODALITIES` (near Finding 14).**
   - *Where:* `src/learnloop/goals/goal_certification.py: required_capabilities_for_facet` (lines 49–78), reading `src/learnloop/vault/models.py: recipe_components` (lines 374–380).
   - *How checked:* Read `goal_certification.py` lines 49–117 and 185–250, `vault/models.py` lines 374–380, and `learner/contract_reachability.py` lines 15–26.
   - *Defect:* `recipe_gaps` (`goal_certification.py:221, 229`) and `contract_reachability.py` filter blueprint components to `CONTRACT_MODALITIES` (`hard`, `path_specific`), and Finding 14 aligns `project_recipe` with that filter. However, `required_capabilities_for_facet` iterates all `recipe_components(recipe)` with **no modality filter**, so a `facilitating` or `instructional_order` component still marks its capability as required for `facet_demonstration` (read by `goals/goal_projection.py:619`, `learner/facet_diagnostics.py:220`, `learner/capability_grid.py:167`, and `daily_plan/headline.py:104`).

5. **`View.projection` drops prior cross-covariance between multiple uncreated coupled facets on the same item (near Findings 7 and 9).**
   - *Where:* `src/learnloop/adaptive_difficulty/state.py: View.projection` (lines 109–160) vs `View.ensure` (lines 262–269).
   - *How checked:* Read `state.py` lines 109–160, 262–269 and `model.py` lines 399–450.
   - *Defect:* When `learned_coupling` is on and an item touches two uncreated facets that are coupled to each other (multi-facet `facet_weights` or soft `loadings`), `View.projection` virtualizes each against the unchanged `bank.has` and sums `coefficient**2 * own` independently (`state.py:127-130`), omitting the positive prior covariance that `View.ensure` creates between them when the item is observed.

6. **`append_adjudication` writes the blended LCB into `certainty_discount` instead of `gc.certainty(posterior)` (near Finding 17).**
   - *Where:* `src/learnloop/attempts/grade_resolution.py: append_adjudication` (line 1483) vs `_interpretation_values` (line 442).
   - *How checked:* Read `grade_resolution.py` lines 347, 442–443, and 1466–1488.
   - *Defect:* Normal interpretations store `certainty_discount = gc.certainty(posterior)` and `shared_certainty_lcb = shared_lcb`. `append_adjudication` writes `certainty_value` into both columns, so on a bounded-trust clarification `certainty_discount` disagrees with the stored posterior's actual certainty.

7. **`dose_report.label` treats a zero curve (`0.0`) as positive sign agreement (near D1).**
   - *Where:* `src/learnloop/adaptive_difficulty/dose_report.py: label` (line 216).
   - *How checked:* Read `dose_report.py` lines 209–219.
   - *Defect:* `math.copysign(1.0, 0.0)` returns `+1.0`, so when `curve_sign == 0.0` (a flat/zero posterior median gain) and the randomized sequence is positive (`lower > 0`), `label` erroneously awards `"tested by randomized offers"`. Fix: check `curve_sign != 0.0` (e.g., `curve_sign * (lower + upper) > 0.0`).

8. **`stop_coin` and sibling `objective_inputs` readers lack a `created_at <= now` time bound (near Finding 11).**
   - *Where:* `src/learnloop/router_objective/stop_coin.py: _decision_stop_responses` (line 227), `offers` (line 268), `handed_over` (line 297), `return_rows` (line 590); `src/learnloop/daily_plan/objective_inputs.py: _return_gaps` (line 165), `_return_model` (line 547), `_duration_spread` (line 571).
   - *How checked:* Read both files at the cited lines.
   - *Defect:* None of these readers bounds its SQL query by `now_iso`, so any historical/as-of evaluation of `objective_inputs.build(..., now_iso=...)` or `stop_coin.handed_over` reads future stop responses, sessions, and latencies.

9. **`run_family_admission_gate` Stage 3 (reverse matching) also reads uncomposed `instrument.rows` (near Finding 22d).**
   - *Where:* `src/learnloop/diagnosis/probe_families.py: run_family_admission_gate` (lines 1584–1587).
   - *How checked:* Read `probe_families.py` lines 407–461 and 1521–1600.
   - *Defect:* Affine-invariant under today's symmetric channel ($r > 1/K$), so no live error today, but would diverge silently if an asymmetric calibrated channel is later introduced. Switch both Stage 2 and Stage 3 to `instrument_conditionals(instrument)`.
