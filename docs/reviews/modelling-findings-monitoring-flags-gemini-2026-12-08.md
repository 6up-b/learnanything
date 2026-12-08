# Statistical Design Review: Anytime-Valid Confidence Sequences for Adaptive-Difficulty Comparison Flags

**Date:** 2026-12-08  
**Scope:** Advisory review of the confidence-sequence construction for the adaptive-difficulty (AD) report's comparison flags (`src/learnloop/adaptive_difficulty/monitoring.py`, `report.py`, gate G-AD3-9).  
**Epistemic labels used throughout:** Every substantive claim is tagged **[Proven]** (verified by code reading or explicit mathematical proof), **[Plausible, unverified]** (quantitatively reasoned from exact analytical formulas and the design note's figures, without running new simulations), or **[Judgment]** (normative statistical or design advice).

---

## Plain-Language Summary (for the Owner)

**Recommendation:** Adopt **Option A** — a fixed multi-scale mixture of normal-mixture confidence sequences (two-sided, $\alpha = 0.05$) — for the AD comparison flags, and record gate G-AD3-9's power check as a failing pre-registration (`0.75` against `0.80`), matching how the project already records its other unreached simulation gates.

**Why:**
1. **Today's sequence fails on LearnLoop's exact data shape.** Tuning its scale parameter $\rho$ from the same data erases the mathematical guard against widening forecast disagreement — exactly what happens as adaptive models diverge from each other. Its worst-case false-alarm rate is not 5.9%; mathematically it reaches 100%.
2. **Option B answers the wrong question.** Its adaptive bets weight early, quiet attempts roughly three times more heavily than recent ones. It can flag "hurting" — advising you to switch off a component — even after that component has adapted and is actively helping.
3. **Option A's power shortfall is tiny and honest.** Reaching 80% power takes roughly 325 first attempts instead of 300 — a negligible difference for an advisory-only report flag. Keep the math valid, keep flags and honest lines consistent, and do not retune parameters to turn a gate green.

---

## 1. Mathematical and Code Audit of the Design Note's Central Claims

*Note on source access:* In this worktree, `git show bc5aae0565:src/learnloop/adaptive_difficulty/monitoring.py` cannot be invoked without reading git metadata outside this checkout directory. Today's (`bc5aae0565`, Amendment A7) exact equations were therefore verified from the line-by-line code-verified modelling paper (`docs/paper/sections/05_adaptive_difficulty.tex`, Eqs. `eq:confidence-sequence` and `eq:confidence-sequence-half`; `docs/paper/CLAIMS.md`; `docs/paper/VERIFY.md`), `docs/reviews/adaptive-difficulty-ad23.md` (A7 and A18), `docs/reviews/modelling-paper-findings-triage.md` (finding 8), and `docs/reviews/modelling-findings-monitoring-design.md`. Current call sites were read directly in `src/learnloop/adaptive_difficulty/report.py`, `arms.py`, `replay.py`, `monitoring.py` (withdrawn draft), and `src/learnloop/sim/ad_gates.py`.

### 1(i) Today's sequence (`bc5aae0565`, A7): Is data-tuned $\rho$ its only flaw, and is 5.5–5.9% a fair measure of the damage?

Today's sequence computes, for paired differences $d_1, \dots, d_n$ with predictable ranges $[a_i, b_i]$, half-ranges $h_i = \max(|b_i - a_i|/2, 10^{-12})$, and $V_n = \sum_{i=1}^n h_i^2$:
$$\hat\rho_n = \frac{n_0 (V_n / n)}{L_\alpha + \ln(1 + L_\alpha)}, \qquad L_\alpha = -2\ln\alpha, \qquad B_n(\hat\rho_n) = \sqrt{2(V_n + \hat\rho_n)\ln\!\left(\frac{\sqrt{(V_n + \hat\rho_n)/\hat\rho_n}}{\alpha}\right)},$$
reporting $\bar d_n \pm B_n(\hat\rho_n)/n$ at $\alpha = 0.05$, $n_0 = 200$.

#### What is valid vs. invalid besides data-tuned $\rho$

- **The two-sided $\alpha$ factor is correct [Proven].** Because the normal-mixture supermartingale mixes $\exp(\lambda S_n - \lambda^2 V_n/2)$ over a symmetric Gaussian prior $\lambda \sim \mathcal{N}(0, 1/\rho)$ on $(-\infty, \infty)$, a single supermartingale $M_n^{\text{NM}}(\rho) = \sqrt{\frac{\rho}{V_n+\rho}}\exp\!\left(\frac{S_n^2}{2(V_n+\rho)}\right)$ yields a *two-sided* confidence sequence directly at level $\alpha$ via Ville's inequality (Robbins 1970; Howard, Ramdas, McAuliffe & Sekhon 2021, *Ann. Stat.* 49(2), Proposition 7 / Eq. (10)). There is no missing factor of 2.
- **Varying $\mu_i$, upward half-range flooring, and absence of running intersection are all valid [Proven].** Conditional Hoeffding's lemma holds for arbitrary conditional means $\mu_i = \mathbb{E}[X_i \mid \mathcal{F}_{i-1}]$; flooring $h_i$ upward at $10^{-12}$ only increases $V_n$ and preserves the supermartingale inequality; and omitting a running intersection is *necessary* when $\bar\mu_n$ varies with $n$ (a running intersection covers only a constant mean).
- **One secondary API defect [Proven]:** Today's sequence does not validate that inputs are finite or that $d_i \in [a_i, b_i]$ (design note Counterexample 6). In `report.py`, `difference_terms` calls `log_loss_difference(p_c, p_b, y)` with binary $y \in \{0.0, 1.0\}$, so $d_i \in \{a_i, b_i\}$ holds automatically for valid finite forecasts, but the function itself fails silently on out-of-range inputs.
- **Caller-level filtration and multiplicity caveats (shared by every sequential construction) [Proven]:**
  1. `arms.prequential` replays eligible *graded* attempts in `(created_at, attempt_id)` order. If an earlier attempt is ungraded/held and later graded, splicing it into the middle violates the sequential filtration (hence the design note's completed-prefix rule). Similarly, retrospective regrades alter past increments across report runs; anytime validity holds across appended rows of one fixed grading history, not simultaneously across revisions.
  2. `report._flags_and_lines` runs up to 5 comparison flags (`sharing`, `coupling`, `reading`, `verdicts`, `lessons`) at marginal $\alpha = 0.05$ each with no multiplicity adjustment across components.
  3. **Audit note on `g_ad3_9` (`src/learnloop/sim/ad_gates.py`, lines 298–306) [Proven]:** In `g_ad3_9`, all five comparison flags are evaluated on the *same* `(worse, p, y)` and `(twin_a, twin_b, y)` draws within each seed, and `MON.comparison_flag` is called only **once at $n = 300$**, not continuously across $t = 1, \dots, 300$. For sequences without a running intersection (A7 and Option A), `g_ad3_9` therefore checks *pointwise* rejection at $n = 300$, not continuous-monitoring validity.

#### Is 5.5–5.9% a fair measure of the damage from data-tuned $\rho$?

**No — as a measure of the defect's severity under the API's anytime-valid contract, 5.5–5.9% severely understates the damage [Proven].**

Let $c_\alpha := \frac{n_0}{L_\alpha + \ln(1 + L_\alpha)} \approx 25.201$ at $\alpha = 0.05, n_0 = 200$. Because $\hat\rho_n = c_\alpha V_n / n$, the variance scale $V_n$ cancels out of the ratio $(V_n + \hat\rho_n)/\hat\rho_n$:
$$\frac{V_n + \hat\rho_n}{\hat\rho_n} = 1 + \frac{n}{c_\alpha} \quad \text{(independent of } V_n\text{!)}.$$
Substituting this into A7's boundary gives the normalized threshold:
$$z_n := \frac{B_n(\hat\rho_n)}{\sqrt{V_n}} = \sqrt{2\!\left(1 + \frac{c_\alpha}{n}\right)\ln\!\left(\frac{\sqrt{1 + n/c_\alpha}}{\alpha}\right)} = \sqrt{\ln n + 2\ln\frac{1}{\alpha} - \ln c_\alpha + O\!\left(\frac{\ln n}{n}\right)}.$$
For a *fixed* $\rho$, growing $V_n$ through $K$ successive orders of magnitude incurs a $\ln(V_n/\rho)$ penalty that grows linearly in $K$, keeping the summed crossing probabilities across fresh scale regimes below $\alpha$. Setting $\hat\rho_n \propto V_n / n$ **completely erases the $\ln V_n$ penalty**, replacing it with $\ln(n/c_\alpha)$.

**Proof of asymptotic 100% Type I error under repeated scale jumps [Proven]:**  
Construct deterministic predictable half-ranges in blocks $j = 1, 2, \dots$ of length $m_j = \lceil (\ln(j+2))^4 \rceil$, ending at $N_j = \sum_{r=1}^j m_r = \Theta(j(\ln j)^4)$. On block $j$, let $h_i = R_j$ with deterministic scales $R_j$ growing fast enough that $\sum_{r < j} m_r R_r \le j^{-2} R_j$, and let $X_i = R_j \varepsilon_i$ with $\varepsilon_i \stackrel{\text{i.i.d.}}{\sim} \text{Rademacher}(\pm 1)$, so $\mu_i \equiv 0$ and $X_i \in [-R_j, R_j]$. At time $N_j$, prior blocks contribute at most $O(j^{-2})$ to $S_{N_j}/\sqrt{V_{N_j}}$ and $O(j^{-4})$ to $V_{N_{j-1}}/V_{N_j}$. Since $z_{N_j} = \sqrt{\ln j + O(\ln\ln j)} = o(m_j^{1/6})$, Cramér's moderate-deviation theorem for i.i.d. Rademacher sums (Petrov 1975, Ch. VIII) gives, for the independent block-$j$ crossing events $E_j = \bigl\{\bigl|\frac{1}{\sqrt{m_j}}\sum_{i \in \text{block } j}\varepsilon_i\bigr| \ge z_{N_j} + O(j^{-2})\bigr\}$:
$$\mathbb{P}(E_j) \sim 2\bigl(1 - \Phi(z_{N_j})\bigr) = \Theta\!\left(\frac{e^{-z_{N_j}^2/2}}{z_{N_j}}\right) = \Theta\!\left(\frac{1}{\sqrt{N_j \ln N_j}}\right) = \Theta\!\left(\frac{1}{j^{1/2}(\ln j)^{5/2}}\right).$$
Because $\sum_{j=2}^\infty j^{-1/2}(\ln j)^{-5/2} = \infty$ and the events $E_j$ are independent, the second Borel–Cantelli lemma gives $\mathbb{P}(\limsup_{j\to\infty} E_j) = 1$, hence $\mathbb{P}(\exists n \ge 1 : |S_n| > B_n(\hat\rho_n)) = 1$.

**Practical severity in LearnLoop:**
- Even inside LearnLoop's clipped log-loss half-range span $[10^{-12}, \ln(199) \approx 5.293]$ (12+ orders of magnitude), an adversary or multi-regime shift can stage multiple $10\times$–$100\times$ jumps; each fresh scale regime buys roughly another 2–3 percentage points of false-exclusion probability. Even with a *single* jump, the triage already measured **6.2%** at 1,000 quiet / 2,000 contested rows (`modelling-paper-findings-triage.md`, finding 8).
- Conversely, for a single learner's actual 300-attempt comparison flag, forecasts do not jump across ten orders of magnitude; they typically make one gradual transition from early near-agreement (when arms share priors and $h_i \approx 0$) to later disagreement ($h_i \sim 0.1\text{--}1.0$). Crucially, **that is the exact adverse direction (quiet $\to$ contested)** that inflates A7's Type I error. So while 5.5–6.2% is a plausible order-of-magnitude indicator for a benign single-transition vault **[Plausible, unverified]**, keeping a sequence whose validity breaks on the exact drift pattern AD produces — and whose worst-case Type I error is 100% — contradicts the contract that continuous monitoring is honest **[Judgment]**.

---

### 1(ii) Is Option A (fixed $\rho$-grid mixture) valid for the plain running average under per-row predictable ranges?

**Yes — [Proven].**

Let $(\mathcal{F}_i)_{i \ge 0}$ be the filtration. Assume for every $i \ge 1$:
1. Bounds $a_i \le b_i$ are finite and $\mathcal{F}_{i-1}$-measurable (predictable), and $X_i$ is $\mathcal{F}_i$-measurable with $X_i \in [a_i, b_i]$ almost surely (enforced in code by refusing non-finite or out-of-range inputs).
2. $\mu_i := \mathbb{E}[X_i \mid \mathcal{F}_{i-1}]$ may vary arbitrarily with $i$ and $\mathcal{F}_{i-1}$.
3. Set $h_i := \max\!\left(\frac{b_i - a_i}{2}, \varepsilon\right)$ (for any fixed $\varepsilon \ge 0$, e.g., $10^{-12}$), $S_n := \sum_{i=1}^n (X_i - \mu_i) = n(\bar X_n - \bar\mu_n)$ where $\bar\mu_n := \frac{1}{n}\sum_{i=1}^n \mu_i$, and $V_n := \sum_{i=1}^n h_i^2$.
4. Fix before seeing any data ($\mathcal{F}_0$-measurable) grid points $\rho_1, \dots, \rho_K > 0$ and nonnegative weights $w_1, \dots, w_K$ with $\sum_{k=1}^K w_k = 1$.

**The supermartingale and proof:**
1. *Conditional Hoeffding (Hoeffding 1963, Lemma 1):* For every fixed $\lambda \in \mathbb{R}$, $\mathbb{E}[\exp(\lambda(X_i - \mu_i)) \mid \mathcal{F}_{i-1}] \le \exp(\lambda^2(b_i - a_i)^2 / 8) \le \exp(\lambda^2 h_i^2 / 2)$. Hence $M_n(\lambda) := \exp(\lambda S_n - \frac{\lambda^2}{2}V_n)$ ($M_0(\lambda) = 1$) is a nonnegative $(\mathcal{F}_n)$-supermartingale.
2. *Normal mixture (Robbins 1970; Howard et al. 2021, Proposition 7):* Integrating $M_n(\lambda)$ against $\lambda \sim \mathcal{N}(0, 1/\rho_k)$ and applying Tonelli's theorem gives the nonnegative supermartingale
   $$M_n^{\text{NM}}(\rho_k) := \int_{-\infty}^{\infty} M_n(\lambda)\sqrt{\frac{\rho_k}{2\pi}} e^{-\rho_k \lambda^2 / 2}\, d\lambda = \sqrt{\frac{\rho_k}{V_n + \rho_k}} \exp\!\left(\frac{S_n^2}{2(V_n + \rho_k)}\right), \qquad M_0^{\text{NM}}(\rho_k) = 1.$$
3. *Discrete $\rho$-grid mixture:* By linearity of conditional expectation and $\mathcal{F}_0$-measurability of $(w_k, \rho_k)$,
   $$M_n^{\text{grid}} := \sum_{k=1}^K w_k M_n^{\text{NM}}(\rho_k) = \sum_{k=1}^K w_k \sqrt{\frac{\rho_k}{V_n + \rho_k}} \exp\!\left(\frac{S_n^2}{2(V_n + \rho_k)}\right)$$
   is a nonnegative $(\mathcal{F}_n)$-supermartingale with $M_0^{\text{grid}} = 1$.
4. *Ville's inequality (Ville 1939) and outward inversion:* $\mathbb{P}(\exists n \ge 1 : M_n^{\text{grid}} \ge 1/\alpha) \le \alpha$. Writing $g_n(s) := \sum_{k=1}^K w_k \sqrt{\frac{\rho_k}{V_n+\rho_k}}\exp\!\left(\frac{s^2}{2(V_n+\rho_k)}\right)$, we have $g_n(0) \le 1 < 1/\alpha$, and $g_n$ is continuous, strictly increasing, and unbounded on $[0, \infty)$. Thus $g_n(B_n) = 1/\alpha$ has a unique solution $B_n > 0$. Computing $\ln g_n(s)$ in log-sum-exp space (avoiding `exp` overflow) and taking the upper bracket $\tilde B_n \ge B_n$ of bisection guarantees
   $$\mathbb{P}\!\left(\forall n \ge 1,\; \bar\mu_n \in \left[\bar X_n - \frac{\tilde B_n}{n},\; \bar X_n + \frac{\tilde B_n}{n}\right]\right) \ge 1 - \alpha.$$

*Necessary implementation conditions:* No running intersection (taking $\bigcap_{t \le n} \mathcal{C}_t$ breaks coverage when $\bar\mu_n$ moves); strict refusal of non-finite or out-of-range inputs; completed-prefix attempt order at the caller.

---

### 1(iii) Predictable plug-in EB / betting (Option B) and whether any valid method for the plain running average beats Option A's power

#### First: Does predictable plug-in EB (`b'`) / betting cover only a weighted average (or constant mean)?

**Yes — [Proven].**

1. **Predictable plug-in empirical Bernstein (`b'`):** Let $w_i = b_i - a_i > 0$, predictable $\hat\mu_{i-1} \in [a_i, b_i]$, predictable $\lambda_i \in [0, 1/w_i)$, $t_i = \lambda_i w_i \in [0, 1)$, and $\xi_i = (X_i - \hat\mu_{i-1})/w_i \in [-1, 1]$. By Fan, Grama & Liu (2012, *SPA* 122(10), Lemma 4.1; used in Howard et al. 2021, Prop. 4.1 and Waudby-Smith & Ramdas 2024, *JRSS-B* 86(1), Thm. 2), $\exp(t\xi - \psi_E(t)\xi^2) \le 1 + t\xi$ for all $\xi \ge -1, t \in [0, 1)$, where $\psi_E(t) = -\ln(1-t) - t$. Taking $\mathbb{E}[\cdot \mid \mathcal{F}_{i-1}]$ and using $1 + u \le e^u$ yields
   $$\mathbb{E}\!\left[\exp\!\left(\lambda_i(X_i - \mu_i) - \psi_E(t_i)\xi_i^2\right) \,\Big|\, \mathcal{F}_{i-1}\right] \le \bigl(1 + \lambda_i(\mu_i - \hat\mu_{i-1})\bigr) e^{-\lambda_i(\mu_i - \hat\mu_{i-1})} \le 1.$$
   Multiplying across $i = 1, \dots, n$ (and symmetrically for $-X_i$) gives two nonnegative supermartingales whose linear term in the exponent is $\pm \sum_{i=1}^n \lambda_i (X_i - \mu_i)$. Dividing by $\sum_{i=1}^n \lambda_i$ yields a valid anytime-valid confidence sequence **specifically for the predictable-weighted average** $\tilde\mu_n := \frac{\sum_{i=1}^n \lambda_i \mu_i}{\sum_{i=1}^n \lambda_i}$, not for $\bar\mu_n = \frac{1}{n}\sum_{i=1}^n \mu_i$. Whenever $\lambda_i$ varies with $i$ — which is the entire mechanism by which PrPl-EB adapts to $\hat\sigma_{i-1}$ and decays as $(i \ln(1+i))^{-1/2}$ — $\tilde\mu_n$ departs from $\bar\mu_n$ whenever $\mu_i$ covaries with $\lambda_i$.
   - *Small factual correction to the prompt's shorthand:* In the design note's §4 table, `[0.145, 0.520]` (covering $\tilde\mu_{200} = 0.333$ and excluding $\bar\mu_{200} = 0$) is **Counterexample 2** (`100 × (+1)` then `100 × (−1)`). On **Counterexample 3** (`10 × (+1)` then `10 × (−1)`), `b'` happened to pass because its bets remained capped at $1/(2w_i) = 0.25$ on both halves (so $\tilde\mu_{20} = 0$), whereas the withdrawn hedged-capital betting draft failed (`[0.061, 0.847]`).
2. **Hedged-capital betting (Waudby-Smith & Ramdas 2024, §4; withdrawn draft):** Here $K_n^\pm(m) = \prod_{i=1}^n (1 \pm \lambda_i^\pm(m)(X_i - m))$ has conditional expectation factor $1 \pm \lambda_i^\pm(m)(\mu_i - m)$, which is $\le 1$ for all $i$ only under a constant mean $\mu_i \equiv m$. Even without the running intersection, note that by $1 + u \le e^u$:
   $$\prod_{i=1}^n \bigl(1 + \lambda_i(\mu_i - m)\bigr) \le \exp\!\left(\sum_{i=1}^n \lambda_i(\mu_i - m)\right).$$
   Thus $M_n := \prod_{i=1}^n \frac{1 + \lambda_i(X_i - m)}{1 + \lambda_i(\mu_i - m)}$ upper-bounds $\prod_{i=1}^n (1 + \lambda_i(X_i - m))$ at $m = \tilde\mu_n$ (for varying $\lambda_i$) or at $m = \bar\mu_n$ (only if $\lambda_i \equiv \lambda$ is **constant** across $i$, which forces $|\lambda|$ below the reciprocal of the *global* worst-case range width $c$ to preserve nonnegativity of every factor).

#### Second: Is there a published or derivable method for the *plain running average* $\bar\mu_n$ with better power than Option A?

To evaluate every candidate quantitatively without inventing simulations, first compute the **exact deterministic moments** of G-AD3-9's alternative (`src/learnloop/sim/ad_gates.py`, lines 294–297, 335–352) **[Proven]**:
- For any clipped forecasts $p_1, p_2 \in [0.005, 0.995]$, $d(0) - d(1) = \operatorname{logit}(p_1) - \operatorname{logit}(p_2)$, so the per-row range width is identically $w_i = |\operatorname{logit}(p_{1,i}) - \operatorname{logit}(p_{2,i})|$.
- In `g_ad3_9`, $p_i \sim \text{Uniform}(0.3, 0.9)$ and the worse forecaster applies a constant logit shift $\delta = 1.2566$ (the exact root of `_shift_for_excess_loss(0.15)`). Hence on **every attempt of every seed**:
  - $w_i \equiv 1.2566$, $h_i \equiv 0.6283$, $h_i^2 \equiv 0.3947$, and $V_{300} \equiv 300 h_i^2 = 118.42$ (deterministic!).
  - $\mathbb{E}[X_i] = 0.1500$, $\mathbb{E}[\operatorname{Var}(X_i \mid p_i)] = \mathbb{E}[p_i(1-p_i)] w_i^2 = 0.3314$, $\operatorname{Var}(X_i) = 0.3333$, so $\mathbb{E}[S_{300}] = 45.00$ and $\operatorname{SD}(S_{300}) = \sqrt{99.99} \approx 10.00$.
  - Crucially, **Hoeffding's $h_i^2 = 0.3947$ is only $1.184\times$ the true variance $0.3333$** — an **8.8%** SD gap (unlike the dose report, where IPW ranges were $11.25\times$ wider than the variance).
- Calibration check of the Gaussian power approximation $1 - \Phi((B_{300} - 45.0)/10.0)$ against the design note's measured G-AD3-9 figures:
  - A7 ($B_{300} = 33.13$): Gaussian approx `0.882` vs. measured `0.865` (offset $-1.7$ pp from slight skewness).
  - Option A ($B_{300} = 37.75$): Gaussian approx `0.766` vs. measured `0.750` (offset $-1.6$ pp).

Now evaluate all five classes of candidates for the plain running average $\bar\mu_n$:

1. **Fixed-$\lambda$ mixture or stitched empirical Bernstein / sub-gamma with global scale $c$ (Howard et al. 2021, Prop. 4.1, Prop. 9, Thm. 1) — valid for $\bar\mu_n$, but mathematically dead at $n = 300$ [Proven].**  
   To keep the linear term equal to $\lambda n(\bar X_n - \bar\mu_n)$, every mixture/stitching component must use a constant $\lambda \in (0, 1/c)$ where $c \ge \sup_i (b_i - a_i) = 2\ln(1/0.005) \approx 10.60$ (strictly $2\ln(199) \approx 10.59$). Even an **oracle** single-$\lambda$ global-$c$ EB (zero mixture/stitching penalty!) attains maximum expected log-martingale value
   $$\max_{\lambda \in (0, 1/c)} \left[\lambda \cdot 45.0 - 300\,\psi_E(\lambda c)\frac{0.3333}{c^2}\right] = 2.686 \quad (\text{at } \lambda = 0.078),$$
   which is strictly below the two-sided threshold $\ln(2/0.05) = 3.689$ (and even below the one-sided threshold $\ln(1/0.05) = 2.996$). That explains why Option (b) got **0.0 power** — and proves no global-$c$ sub-exponential or sub-gamma empirical-Bernstein mixture or stitching can clear G-AD3-9.

2. **Derivable per-row hybrid EB / Hoeffding (switching predictably between Fan–Grama–Liu EB and Hoeffding at constant $\lambda$) — valid for $\bar\mu_n$, removes the global $c$ wall, yet *still* loses to Hoeffding on G-AD3-9 [Proven].**  
   Because $w_i = b_i - a_i$ is $\mathcal{F}_{i-1}$-measurable, for any fixed $\lambda > 0$ and fixed cap $\tau \in (0, 1)$ (e.g., $\tau = 1/2$), define the per-row factor
   $$F_i(\lambda) := \begin{cases} \exp\!\left(\lambda(X_i - \mu_i) - \psi_E(\lambda w_i)\left(\frac{X_i - \hat\mu_{i-1}}{w_i}\right)^2\right), & \text{if } \lambda w_i \le \tau, \\ \exp\!\left(\lambda(X_i - \mu_i) - \frac{\lambda^2 h_i^2}{2}\right), & \text{if } \lambda w_i > \tau. \end{cases}$$
   Because the branch indicator $\mathbf{1}\{\lambda w_i \le \tau\}$ is $\mathcal{F}_{i-1}$-measurable, $\mathbb{E}[F_i(\lambda) \mid \mathcal{F}_{i-1}] \le 1$ on every row regardless of $\mu_i$, so $\prod_{i=1}^n F_i(\lambda)$ (and any fixed mixture over $\lambda$) is a valid supermartingale for the **plain running average** $\bar\mu_n$ without any global $c$ cap.  
   *Why it still does not help G-AD3-9:* At the operating $\lambda \approx 0.30\text{--}0.38$ needed at $n = 300$ ($t = \lambda w_i \approx 0.38\text{--}0.48$), the higher-order terms in $\psi_E(t) = \frac{t^2}{2}(1 + \frac{2}{3}t + \frac{1}{2}t^2 + \dots)$ inflate the variance penalty by $1.3\text{--}1.5\times$ over $\frac{t^2}{2}$, **more than wiping out** the modest 15.5% variance saving ($\operatorname{Var}(X_i)/h_i^2 = 0.845$). Explicitly, at $\lambda = 0.35$ ($t = 0.440$), the expected per-row EB penalty is $0.0295$ vs. Hoeffding's $0.0242$ (22% *worse*). Per-row hybrid EB wins only when $\operatorname{Var}(X_i) \ll h_i^2$ (e.g., $p_i^*$ near $0.99$); in AD's practice band ($p \approx 0.70\text{--}0.80$), Hoeffding's $h_i^2$ is already near-tight.
   - **Key structural insight [Proven]:** Option `b'` (PrPl-EB) beat Option A on G-AD3-9 (`0.83` vs. `0.75`) **not** because of empirical-Bernstein variance adaptivity, but because Option A paid a **14.3% boundary-width tax** ($37.75 / 33.03 = 1.143$) for spreading equal prior weight across 12 scales spanning six orders of magnitude ($10^{-3}$ to $4194$), whereas PrPl-EB paid zero mixture penalty by using a single adaptive trajectory $\lambda_i$ at the price of distorting the estimand.

3. **Stitched sub-Gaussian boundary on $V_n = \sum h_i^2$ (Howard et al. 2021, Theorem 1, Eq. (10)) — valid for $\bar\mu_n$, but wider than Option A unless its scale floor $m$ is set near $V_{300}$ [Proven].**  
   With Howard et al.'s standard polynomial-stitching parameters ($\eta = 2.041, s = 1.4, \zeta(s) = 3.106$, two-sided $\alpha/2 = 0.025$), at $V_{300} = 118.42$ the boundary is $B = 43.31$ at $m = 1$, $41.10$ at $m = 10$, and $35.36$ at $m = 100$ (comparable to Option A's $37.75$ only once $m$ is tuned close to $V_{300}$, which sacrifices small-$V$ performance just like a single large $\rho$).

4. **Using the forecaster's own predictable variance $p_i(1-p_i)w_i^2$ — invalid [Proven].**  
   Neither forecaster is assumed calibrated (detecting miscalibration is the point of the flag). If $p_{1,i} = 0.99, p_{2,i} = 0.95$ while true $p_i^* = 0.50$, the predicted variance understates true conditional variance by $5\text{--}25\times$ and breaks the supermartingale inequality.  
   *Subtle binary-outcome exception (and why it fails LearnLoop's null):* Because $Y_i \in \{0, 1\}$, $X_i \in \{a_i, b_i\}$ is a two-point variable whose exact conditional distribution is determined by $\mu_i$, so $\mathbb{E}[e^{\lambda X_i} \mid \mathcal{F}_{i-1}]$ is strictly increasing in $\mu_i$ for $\lambda > 0$. Thus $\prod_i \frac{e^{\lambda X_i}}{\phi_i(\lambda)}$ (with $\phi_i(\lambda) = \frac{-a_i e^{\lambda b_i} + b_i e^{\lambda a_i}}{b_i - a_i}$) is a valid e-process for the *every-step* dominance null $H_0^{\text{all}}: \forall i, \mu_i \le 0$. **However**, $H_0^{\text{all}}$ fails even under G-AD3-9's null (`twin_a` vs. `twin_b`), where $\mu_i > 0$ on roughly half of attempts while $\bar\mu_n \approx 0$.

5. **Differently chosen fixed grid or prior over $\rho$ informed only by range bounds and $(\Delta = 0.15, n = 300)$ — valid for $\bar\mu_n$; can beat 0.80, with explicit trade-offs [Proven / Plausible, unverified].**  
   - *Spacing density barely matters:* An equal-weight geometric grid over $[\rho_{\min}, \rho_{\max}]$ approximates the log-uniform prior $\frac{d\rho}{\rho\ln(\rho_{\max}/\rho_{\min})}$. Keeping the same $\sim 10^6\times$ span with 12 points (factor 4), 8 points (factor 8), or 6 points (factor 16) gives nearly identical boundaries at $V = 118.42$: $37.75$, $37.74$, and $37.85$.
   - *Only narrowing the span or concentrating prior weight recovers power:* A single $\rho_{80} = 16.41$ derived from $(\Delta = 0.15, n = 300, \alpha = 0.05, \text{power } 0.80)$ achieves $B = 33.04$ (**provably $\ge 0.865$ power** on G-AD3-9); a 5-point geometric grid centered at $\rho_{80}$ (`[0.256, 2.05, 16.4, 131, 1050]`) gives $B = 36.26$ (Gaussian power `0.809`, skew-adjusted $\approx 0.79$); putting 50% prior weight on $\rho_{80}$ and 50% on Option A's 12-point grid gives $B = 34.78$ (Gaussian power `0.847`, skew-adjusted $\approx 0.83$, and only 6% wider than Option A at $V = 0.1$). All of these are evaluated in Section 3 alongside the one-sided sequence.

---

## 2. Which Estimand Matches the Flags' Purpose?

The comparison flags advise one learner, reading `learnloop ad report` occasionally, on a **forward-looking** decision: whether to flip a component's kill switch off (`promoted_predictor`, `learned_coupling`, `reading_opportunities`, `reading_self_check`, `lesson_opportunities`). Because the forecasters adapt over time, two temporal regimes matter:
- **Early burn-in pain, later benefit:** A component hurts on attempts $1\dots 30$ (prior mismatch before adaptation) and helps or breaks even thereafter. The owner wants to **keep** it on.
- **Early harmlessness, later degradation:** A component agrees early (small differences or good first subject) and later degrades (new subject, bad coupling, expertise reversal). The owner wants to **detect** the degradation.

### Evaluating Option B's predictable-weighted average $\tilde\mu_n = \frac{\sum \lambda_i \mu_i}{\sum \lambda_i}$

**Option B's weighted estimand is unambiguously a defect for this purpose, not closer to what the reader wants [Proven + Judgment].**

In PrPl-EB (`b'`), the weights are $\lambda_i = \min\!\left(\sqrt{\frac{2\ln(2/\alpha)}{\hat\sigma_{i-1}^2 \cdot i \ln(1+i)}},\; \frac{1}{2 w_i}\right)$. Because $\lambda_i$ decays as $(i \ln(1+i))^{-1/2}$ and drops whenever $\hat\sigma_{i-1}$ rises, **PrPl-EB is strictly anti-recency weighted**:
- On G-AD3-9's steady-state variance ($\sigma^2 = 0.333$), $\lambda_1 \approx 0.398$ while $\lambda_{300} \approx 0.114$ — **attempt 1 receives 3.5× more weight than attempt 300 [Proven].**
- **Concrete failure case 1 (false alarm from stale burn-in):** Counterexample 2 (`100 × (+1)` followed by `100 × (−1)`). The component hurt during burn-in and has been strongly helping for the entire second half. The running average is $0$ and recent performance is $-1$, yet `b'` reports `[+0.145, +0.520]` (covering $\tilde\mu_{200} = +0.333$) and **fires a "hurting" flag telling the owner to switch off a component that is actively helping [Proven].**
- **Concrete failure case 2 (blindness to late degradation):** Reverse the pattern (`100 × (−0.05)` with low early variance, then `100 × (+0.20)` after a regime change). Early good rows get high $\lambda_i$; once harm begins, both $i$ and $\hat\sigma_{i-1}$ jump, collapsing $\lambda_i$ on the very rows where the component is hurting.
- **Inspectability failure:** No plain-language sentence explains $\sum \lambda_i \mu_i / \sum \lambda_i$ to a non-statistician when the weights are an opaque byproduct of historical variance estimates and range caps.

### Comparing the remaining estimands

| Candidate estimand | What it measures | Concrete failure case | Fit for $n=1$ sparse AD flags |
|---|---|---|---|
| **Plain running average** $\bar\mu_n = \frac{1}{n}\sum_{i=1}^n \mu_i$ | Cumulative average excess log loss so far (matches reported `mean` and cumulative prequential regret; Choe & Ramdas 2023) | *Late-onset harm diluted by history:* 500 helpful attempts ($\mu = -0.10$) followed by $+0.15$ harm requires $>333$ bad attempts to cross zero. *Burn-in drag:* early bad streak fades only as $1/n$. | **Best primary estimand [Judgment].** Full sample efficiency ($n_{\text{eff}} = n$), transparent, valid under G-AD3-9's fluctuating null (`twin_a`/`twin_b`). |
| **Recency-weighted average** (fixed increasing weights, e.g. $w_i = i$; or exponential forgetting $\gamma^{n-i}$) | Emphasizes later attempts | *Exponential forgetting* $\gamma^{n-i}$ is **not a martingale** in $n$ (past weights change with $n$), requiring costly multi-start stitching **[Proven]**. *Fixed weights* $w_i = i$ remain a valid supermartingale but cut effective sample size to $n_{\text{eff}} \approx \frac{3}{4}n$ (25% power loss on already-sparse $n=1$ data) and introduce an arbitrary weighting exponent. | Poor for flags at $n=1$; even full $n = 300$ barely clears 0.75–0.80 power. |
| **Test on a recent window** (e.g. last $W = 100$ first attempts) | Current regime performance | At $W = 100$ on a 0.15-nat harm ($S_{100} = 15, V_{100} = 39.5$), any valid anytime boundary exceeds $20 > 15$ (power well below 50%); unadjusted rolling windows fail under peeking, and adjusted rolling windows lose even more power. | Unusable for flagging; **useful only as a purely descriptive line** (non-flagging recent mean beside the flag) **[Judgment]**. |
| **Sequential test of "ever harmful by $\ge \delta$"** ($H_0: \forall i, \mu_i \le \delta$, e.g. CUSUM / e-detector, Shin, Ramdas & Rinaldo 2022) | Whether any local regime had $\mu_i > \delta$ | *Fatal under adaptive-forecaster null:* When two equally good forecasters fluctuate (`twin_a`/`twin_b`), $\mu_i > 0$ on ~50% of attempts. At $\delta = 0$, a changepoint detector fires on transient topic-specific bad patches even for a net-helpful component; choosing $\delta > 0$ introduces a hand-set constant. | Wrong null for comparing two adaptive forecasters **[Judgment]**. |

**Summary for Section 2 [Judgment]:** The **plain running average $\bar\mu_n$** is the right estimand for the comparison flags. Its one real blind spot (late-onset degradation after a long helpful history) is much better addressed by displaying a purely descriptive recent-window mean alongside the flag — and noting that adopting a new coupling version already starts a fresh protection/coupling evaluation — than by distorting the flag's own estimand.

---

## 3. Unlisted Alternatives: Validity, Power, and Costs

All boundary widths below are exact deterministic values at G-AD3-9's $V_{300} = 118.42$ ($\mathbb{E}[S_{300}] = 45.00$, $\operatorname{SD}(S_{300}) = 10.00$). Power figures marked "analytical" use $1 - \Phi((B - 45.0)/10.0)$ minus the observed $\approx 1.6$ pp skewness offset between Gaussian approximation and the design note's measured figures for A7 (`0.882` vs. `0.865`) and Option A (`0.766` vs. `0.750`); they are **[Plausible, unverified]** unless stated as **[Proven]**.

| Approach | Valid for $\bar\mu_n$ under continuous peeking? | Exact $B_{300}$ at $V=118.42$ | Expected G-AD3-9 power (req. $\ge 0.80$) | Main cost |
|---|---|---|---|---|
| Today A7 (data-tuned $\rho$, 2-sided) | **No** [Proven] (worst-case 100%) | `33.13` | `0.865` (measured) | Invalid under AD's quiet $\to$ contested drift |
| Option A (12-pt $\rho$-grid, 2-sided $\alpha=0.05$) | **Yes** [Proven] | `37.75` | `0.750` (measured) | Fails 0.80 at $n=300$ (hits 0.80 at $n \approx 325$) |
| **3.1** Single pre-specified $\rho_{80} = 16.41$ (2-sided $\alpha=0.05$) | **Yes** [Proven] | `33.04` | **$\ge 0.865$ [Proven]** | **3–10× wider** at small $V \le 1$; post-hoc narrowing to G-AD3-9's scale |
| **3.2a** One-sided Option A (same 12-pt grid, $\alpha=0.05$) | **Yes** [Proven] (harmful side) | `35.20` | `~0.82` [Plausible, unverified] | Breaks parity with `honest_line` (`helping`/`hurting`); doubles 5-flag multiplicity; post-hoc $\alpha$ relaxation |
| **3.2b** Asymmetric 2-sided Option A ($\alpha_{\text{harm}}=0.04, \alpha_{\text{help}}=0.01$) | **Yes** [Proven] | `36.05` | `~0.80` [Plausible, unverified] | Razor-thin at 0.80; arbitrary 4:1 split constant |
| **3.3** Alpha-spending ($K=5$ looks, Pocock / OBF) | **Asymptotic only** (scheduled looks only); exact Hoeffding-Bonferroni **invalid** for random $V_n$ [Proven] | `26.26` (Pocock) / `22.20` (OBF) | `>0.95` [Plausible, unverified] | Needs hand-set schedule & $N_{\max}$; breaks if owner runs CLI off-schedule; not finite-sample valid |
| **3.4** Fixed-$n$ interval labelled descriptive (2-sided 95%) | **No** [Proven] (peeking $\to 100\%$) | `21.33` ($z$, Hoeffding $V$) | `>0.99` [Plausible, unverified] | Violates spec §8.3/§10.4; reintroduces peeking-driven false switches (and `_field_rule` already has a fixed-$n$ bootstrap) |
| **3.5** Bayesian comparison (raw Bayes factor $\sigma(S_n)$ or credible interval) | **No** [Proven] | `2.94` (raw BF $>19$) | High, but **~21% null false-flag rate** at $n=300$ [Plausible, unverified] | Raw BF is invalid under $\mathcal{M}$-open misspecification; credible interval lacks peeking validity; "safe" Bayes factor reduces back to normal mixture |

### Detailed evaluation of each unlisted option

#### 3.1 Pre-specifying a single $\rho$ from the pre-registered alternative ($\Delta = 0.15$ nats at $n_0 = 300$)
- **Derivation (zero hand-set constants) [Proven]:** Minimizing $B(V; \rho)^2 = 2(V+\rho)\bigl[\frac{1}{2}\ln(1 + V/\rho) + \ln(1/\alpha)\bigr]$ over $\rho > 0$ yields $\rho_{\text{opt}}(V) = V / u^*$ where $u^* - \ln(1+u^*) = 2\ln(1/\alpha)$ (Howard et al. 2021, Prop. 7; $u^* = 8.2120$ at $\alpha = 0.05$), giving $B_{\min}(V) = \sqrt{(u^*+1)V} \approx 3.0351\sqrt{V}$. Solving for the largest variance $V_{80}$ at which $B_{\min}(V) + z_{0.80}\sqrt{V} = n_0 \Delta = 45.0$ ($z_{0.80} = \Phi^{-1}(0.80) = 0.8416$) gives
  $$V_{80} = \left(\frac{n_0 \Delta}{\sqrt{u^*+1} + z_{0.80}}\right)^2 = 134.74, \qquad \rho_{80} = \frac{V_{80}}{u^*} = 16.41.$$
  (The 50%-power knife-edge $B_{\min}(V) = n_0\Delta$ gives $\rho_{50} = 26.77$, $B_{300} = 33.40$.)
- **Validity and power [Proven]:** Strictly valid for $\bar\mu_n$, closed-form, no bisection. Because $V_{300} \equiv 118.42$ is deterministic in `g_ad3_9`'s alternative and $B(118.42; 16.41) = 33.042 < 33.127 = B^{\text{A7}}(118.42)$, every seed A7 flags at $n=300$ is also flagged by fixed $\rho_{80}$ — **provably giving G-AD3-9 power $\ge 0.865$** without running a simulation. Under G-AD3-9's null (`twin_a`/`twin_b`, $\mathbb{E}[V_{300}] \approx 13.5$), $\rho_{80} = 16.41$ is slightly conservative relative to optimal, so `null quiet` stays $\ge 0.99$ **[Plausible, unverified]**.
- **Cost (the catch) [Proven]:** A single $\rho = 16.41$ imposes a variance burn-in floor of $\sqrt{2\rho\ln(1/\alpha)} \approx 9.9$. Across scales $V \in \{0.1, 1.0, 5.0, 118.4, 2000\}$, its boundary compared to Option A is:
  - $V = 0.1$: `9.95` vs. Option A's `1.11` (**9.0× wider**);
  - $V = 1.0$: `10.26` vs. Option A's `3.48` (**2.95× wider**);
  - $V = 5.0$: `11.57` vs. Option A's `7.76` (**1.49× wider**);
  - $V = 118.4$: `33.04` vs. Option A's `37.75` (12.5% narrower).
  For low-disagreement components (`reading`, `verdicts`, `lessons`), early attempts ($n = 20\text{--}80$) where two miscalibrated arms differ by $0.2\text{--}0.4$ logits, or `scoring._paired`, fixed $\rho_{80} = 16.41$ severely degrades sensitivity. Furthermore, switching from a multi-scale grid to a single $\rho$ optimized right near G-AD3-9's $V_{300} = 118.4$ after seeing Option A fail 0.80 is hard to separate from tuning to pass the gate **[Judgment]**.

#### 3.2 One-sided confidence sequence (same fixed 12-point grid as Option A)
- **Derivation and validity [Proven]:** Mixing $\exp(\lambda S_n - \frac{\lambda^2}{2}V_n)$ over the half-normal prior $p_\rho^+(\lambda) = 2\sqrt{\frac{\rho}{2\pi}} e^{-\rho\lambda^2/2}\mathbf{1}\{\lambda > 0\}$ yields the one-sided normal-mixture supermartingale (Howard et al. 2021, Prop. 6 / Appendix A.4):
  $$M_n^+(\rho_k) = 2\sqrt{\frac{\rho_k}{V_n + \rho_k}}\exp\!\left(\frac{S_n^2}{2(V_n + \rho_k)}\right)\Phi\!\left(\frac{S_n}{\sqrt{V_n + \rho_k}}\right), \qquad M_0^+(\rho_k) = 1.$$
  Averaging equally over Option A's exact 12-point grid ($\rho_k = 10^{-3}\cdot 4^k, k = 0\dots 11$) gives a valid level-$\alpha$ one-sided lower confidence sequence $\bar\mu_n \ge \bar X_n - B_n^+/n$ for $\bar\mu_n$, valid across all scales $V$ with zero grid tuning.
- **Power [Plausible, unverified]:** At $V_{300} = 118.42$ and $\alpha = 0.05$, $B_{300}^+ = 35.202$ (6.75% tighter than two-sided Option A's $37.750$ at every scale $V$), raising Gaussian power from `0.766` to `0.836` — skew-adjusted **~0.82** — while keeping `null quiet` comfortably above 0.95 (doubling the comparison flags' tiny null rate from ~0.3–0.5% to ~0.7–1.0% at $n=300$, and adverse-null harmful-side miss from ~0.7% to ~1.4%).
- **Costs [Proven + Judgment]:**
  1. **Conflict with `honest_line` (`report.py`, lines 119–126):** `honest_line` prints `"helping"`, `"hurting"`, or `"can't tell yet"` from the same sequence returned by `comparison_flag`. A one-sided $\alpha = 0.05$ flag either forces `honest_line` to drop `"helping"`, lowers `honest_line`'s two-sided coverage to 90%, or creates an inspectability contradiction where the auto-flag fires `"hurting"` while the two-sided 95% honest line says `"can't tell yet"`. (An asymmetric two-sided split such as $\alpha_{\text{harm}} = 0.04, \alpha_{\text{help}} = 0.01$ resolves the contradiction but lands right on the razor's edge at ~0.80 and introduces an arbitrary 4:1 constant.)
  2. **Doubles unadjusted multiplicity across 5 flags:** Raises the worst-case union bound across 5 simultaneous flags from $5 \times 0.025 = 12.5\%$ to $5 \times 0.05 = 25\%$ (though practical adverse-null inflation is much smaller).
  3. **Post-hoc optics:** Pre-registration §1.4 and A7 fixed two-sided $\alpha = 0.05$. Relaxing the harmful-side tail from $0.025$ to $0.05$ immediately after two-sided Option A measured 0.75 looks like moving a goalpost to pass G-AD3-9, even though one-sided genuinely matches the flag's asymmetric action.

#### 3.3 Alpha-spending over a small number of scheduled looks
- **Validity [Proven]:** Two pitfalls:
  1. Standard group-sequential boundaries (Pocock 1977; O'Brien & Fleming 1979; Lan & DeMets 1983) are **asymptotic** Brownian-motion approximations; they assume Gaussian increments and a pre-specified maximum information horizon $I_{\max}$, neither of which holds for an open-ended $n = 1$ vault with skewed log-loss differences and drifting predictable ranges.
  2. Crucially, a naive non-parametric Hoeffding–Chernoff union bound $\sqrt{2 V_{n_j}\ln(2/\alpha_j)}$ at scheduled looks $n_1, \dots, n_K$ is **invalid when $V_{n_j}$ is random (predictable)**, because optimizing $\lambda = S_{n_j}/V_{n_j}$ depends on $V_{n_j}$ after past outcomes are realized. Making a finite-look bound finite-sample valid for random $V_n$ requires a self-normalized / mixture supermartingale anyway — which is *already* continuously valid, so restricting looks buys nothing.
- **Power [Plausible, unverified]:** Asymptotic Pocock ($K=5$, two-sided $z = 2.413$) gives $B = 26.26$ (power ~0.97); OBF final look ($z = 2.040$) gives $B = 22.20$ (power ~0.99).
- **Costs [Judgment]:** Requires hand-setting a look schedule and horizon $N_{\max}$, and breaks whenever the owner runs `learnloop ad report` off-schedule (unless the report artificially freezes flags between multiples of 200 selections, hiding available data).

#### 3.4 Dropping anytime-validity for a fixed-$n$ interval labelled descriptive
- **Validity and power [Proven / Plausible, unverified]:** A fixed-$n$ 95% $z$/$t$ interval (or `_field_rule`'s existing percentile bootstrap) is asymptotically valid only at a *single* pre-specified $n$ (and the i.i.d. bootstrap additionally ignores martingale dependence). At $n = 300$, fixed-$n$ power exceeds 0.99. Under repeated checking, however, continuous peeking inflates false exclusions to 20–30%+ by $n = 300$ and 100% asymptotically by the law of the iterated logarithm. (Note that `g_ad3_9` checks only at $n = 300$, so a fixed-$n$ interval would misleadingly pass G-AD3-9 despite being invalid under monitoring!)
- **Costs [Judgment]:** Unlike the dose report — where *no* valid sequential method achieves usable power at $n=1$ volume (0–1% at 200 rows) — the comparison flags *do* have usable anytime-valid power (75% at 300 rows, 80% by ~325 rows). Dropping anytime-validity here contradicts `spec_adaptive_difficulty_v1.md` §8.3 and §10.4 and leaves the owner exposed to peeking-driven premature kill-switch flips.

#### 3.5 Bayesian comparison (posterior probability the component hurts)
- **Validity and calibration caveats [Proven]:**
  1. *Direct prequential Bayes factor:* Since $S_n = \sum_{i=1}^n (\ell(p_{1,i}, y_i) - \ell(p_{2,i}, y_i)) = -\ln\frac{P_1(y_{1:n})}{P_2(y_{1:n})}$, equal prior odds give $P(M_2 \text{ better} \mid y_{1:n}) = \sigma(S_n)$. However, $e^{S_n}$ is an e-process **only if $M_1$ is the exact data-generating truth**. In LearnLoop's $\mathcal{M}$-open setting where neither arm is exact, $\mathbb{E}[e^{X_i} \mid p_i^*] > 1$ routinely (e.g., $p_i^* = 0.5, p_1 = 0.3, p_2 = 0.7 \implies \mathbb{E}[e^{X_i}] = 1.381$). Under G-AD3-9's null (`twin_a`/`twin_b`, $\operatorname{SD}(S_{300}) \approx \sqrt{13.5} \approx 3.67$), flagging at $\sigma(S_{300}) > 0.95$ ($S_{300} > \ln 19 = 2.94$, only $0.80\sigma$) produces **~21% false flags at $n=300$ alone** **[Plausible, unverified]**, badly failing `null quiet >= 0.95`.
  2. *Hierarchical Bayesian model on score differences* ($X_i \sim \mathcal{N}(\mu, \sigma_i^2)$ with prior $\mu \sim \mathcal{N}(0, \tau_0^2)$): Lacks frequentist anytime-valid error control under optional stopping, depends on a hand-set prior variance $\tau_0^2$ and parametric normality, and — once calibrated for optional stopping and misspecification via safe Bayes factors (Grünwald, de Heide & Koolen 2024) — **reduces mathematically back to the normal-mixture supermartingale** $M_n^{\text{NM}}(\rho)$ already on the table.

---

## 4. Recommendation, Pre-Registration Amendment, and Handling of Gate G-AD3-9

### Recommendation [Judgment]

Adopt **Option A: the two-sided fixed $\rho$-grid normal-mixture confidence sequence** ($\alpha = 0.05$, $\rho_k = 10^{-3}\cdot 4^k$ for $k = 0, \dots, 11$, equal weights $w_k = 1/12$, outward log-space bisection, no running intersection, strict input validation, completed-prefix attempt order) across `comparison_flag`, `honest_line`, `_field_rule`, and `scoring._paired` (while confirming Option (d) for the dose report).

**The three reasons that decide it:**
1. **Proven validity for the right estimand across all variance scales.** Option A is the simplest construction proven to cover the plain running average $\bar\mu_n$ uniformly over time and across six orders of magnitude of predictable variance $V_n$, with zero data-dependent tuning and without Option B's anti-recency distortion or single-$\rho$'s 3–10× small-$V$ blindness.
2. **One coherent, inspectable monitor everywhere, with built-in multiplicity protection.** Keeping two-sided $\alpha = 0.05$ guarantees that `comparison_flag`, `honest_line` (`"helping" / "hurting" / "can't tell yet"`), `_field_rule`, and `scoring._paired` never contradict each other. Its conservatism (1.4% two-sided adverse-null miss, ~0.7% harmful-side) provides practical protection against running 5 comparison flags simultaneously without Bonferroni adjustment.
3. **Zero tuning to pass a gate — and the power cost is negligible in practice.** Analytically, Option A reaches 80% power on G-AD3-9's 0.15-nat harm at **$n \approx 325$ first attempts** ($B_{325} = 39.29$, half-width $0.1209$ vs. $B_{300} = 37.75$, Gaussian power `0.818`, skew-adjusted `~0.80` **[Plausible, unverified]**) — only **~25 additional attempts** beyond 300. For an advisory-only report flag that triggers no automatic action, paying ~25 extra attempts is far cheaper than keeping an invalid sequence, distorting the estimand, losing small-scale sensitivity, or bending $\alpha$ post hoc to turn a gate green.

*(Explicit owner override path: If the owner judges that flags should be defined strictly as one-sided $\alpha = 0.05$ tests matching the gates' 5% harmful-side cap — accepting either a decoupled `honest_line` or a 90% two-sided `honest_line` and doubled 5-flag multiplicity — then **one-sided Option A on the exact same 12-point grid** is the cleanest alternative, since it preserves validity, scale adaptivity, and the running-average estimand without tuning any grid parameter.)*

### What to write into the pre-registration amendment (replacing withdrawn A18)

Record a new amendment (e.g., **A19**, superseding withdrawn A18) in `docs/reviews/adaptive-difficulty-ad23.md` containing:
1. **Candid post-hoc disclosure:** Explicitly state that this amendment is made **after** the §3.1, §3.4, triage finding-8, and design-note measurement results were observed; all earlier figures (§3.1, §3.4) stand as reported, and no gate pass threshold, scenario, or seed is changed.
2. **Estimand per caller:** Plain running average of conditional expectations $\bar\mu_n = \frac{1}{n}\sum_{i=1}^n \mathbb{E}[X_i \mid \mathcal{F}_{i-1}]$ for AD comparison flags, `honest_line`, `_field_rule`, and forecast-audit paired intervals (`scoring._paired`).
3. **Exact mathematical construction and separation of published vs. local choices:**
   - *Published theorems:* Conditional Hoeffding's lemma (Hoeffding 1963), normal-mixture supermartingale (Robbins 1970; Howard et al. 2021, Proposition 7), Ville's inequality (Ville 1939), and sequential forecaster comparison estimand (Choe & Ramdas 2023).
   - *Local engineering choices (explicitly labelled local, not published defaults):* The 12-point geometric grid $\rho_k = 10^{-3}\cdot 4^k$ ($k = 0\dots 11$) with equal weights $w_k = 1/12$, spanning $V/u^*$ from small-disagreement regimes ($V \sim 10^{-2}$) to clipped log-loss extremes ($V \sim 3 \times 10^4$); half-range floor $10^{-12}$; log-sum-exp outward bisection returning an upper bracket $\tilde B_n$ with $\ln M_n^{\text{grid}}(\tilde B_n) \ge \ln(1/\alpha)$; no running intersection; strict refusal of non-finite values/bounds or rows violating $x_i \in [a_i, b_i]$.
4. **Filtration contract and stated limitations:** Rows enter strictly in chronological attempt order (or presentation order for `scoring._paired`) as a **completed prefix** up to the first ungraded/unresolved row. Explicitly state that anytime validity holds across appended rows of one fixed grading history and does *not* hold simultaneously across retrospective regrades that edit past rows, nor is $\alpha$ Bonferroni-adjusted across the 5 comparison flags.
5. **Direct validity tests:** Keep deterministic tests asserting Counterexamples 1, 2, 3, and 6 (refusal on out-of-range/non-finite inputs), plus both the single-jump and a multi-jump adverse null monitored continuously at every step.

### What to do about Gate G-AD3-9

- **Record G-AD3-9's comparison-flag power condition as a failing pre-registration (`0.75` vs. required `>= 0.80`) via a strict `xfail` in `tests/test_ad23_sim.py`**, citing the measured figures (`0.75` power, `0.99` null quiet) alongside the standing §3.1/§3.4 A7 figures (`0.865`, `0.99`). This matches the exact precedent established by owner decision 2026-10-19 for G-AD2-18, G-AD3-6, G-AD3-7, G-AD3-8, G-AD3-11, and G-AD3-15.
- **Do not lower the 0.80 threshold, do not increase `attempts` from 300 to 325 inside the existing gate, and do not retune the $\rho$ grid.** Record transparently in `adaptive-difficulty-ad23.md` why the gate turned from passing to failing: A7's `0.865` relied on invalid data-dependent $\rho$ peeking that acted like an oracle for $V_{300} = 118.4$; once scale-agnostic validity is restored at two-sided $\alpha = 0.05$, detecting a 0.15-nat harm with 80% power requires roughly 325 first attempts rather than 300.
- **Add a separate, non-gating monitoring test (leaving `g_ad3_9` unchanged):** Because `g_ad3_9` currently evaluates all 5 comparison flags on identical draws at a single horizon $n = 300$, add a companion unit test verifying continuous-monitoring null quietness across $t = 1 \dots 300$ with independent draws per flag, so anytime-validity is tested directly rather than only pointwise at $n = 300$.
