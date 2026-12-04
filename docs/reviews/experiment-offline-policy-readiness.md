# Offline policy readiness v1

Question: does the AD observation model captured before presentation predict eligible cold answers better than a past-only marginal baseline, and how much supported evidence exists for the logged router, D21 Reader dose, and stop-offer experiments?

This implements section 4 of `offline-policy-discovery-scoping.md`. It is a script, not a product policy, simulator, calibration fit, or serving change. No files under `src/` change. It does not call a model, rebuild, migrate, or install a policy.

## Inputs and usage

Prepare **backup-API copies**, with their matching `learnloop.toml` and material, in a separately authorized operation. The script takes existing copy directories, not a live vault or a naked main SQLite file. Do not copy the main file of an active WAL database. Run from this checkout with the prepared environment:

```sh
mkdir -p .codex-scratch/{home,codex,cfg,tmp}
env -i PATH="$PWD/.venv/bin:$PATH" HOME="$PWD/.codex-scratch/home" CODEX_HOME="$PWD/.codex-scratch/codex" \
  LEARNLOOP_CONFIG_DIR="$PWD/.codex-scratch/cfg" LANG=C.UTF-8 TMPDIR="$PWD/.codex-scratch/tmp" \
  python scripts/offline_policy_readiness.py COPY_A COPY_B \
  --as-of 2026-12-04T23:59:59Z --source-revision "$(git rev-parse HEAD)" \
  --block-days 7 --seed 20261204 --out readiness.json
```

`COPY_A` and `COPY_B` stand for existing, authorized copy directories; omit the second for one copy. The cutoff, block size, seed and revision must be chosen before inspecting scores. Seven days is an example, not a fitted or inherited adequacy threshold. Choose blocks long enough to make dependence between blocks plausible; the report also checks twice that duration. The source revision is supplied explicitly; the report additionally hashes the script bytes, so an uncommitted script is identifiable.

JSON goes to the new, mode-0600 `--out` file. Markdown counts and statistics go to stdout. The output cannot be inside any input copy, an existing file, a symlink, or a device/stdout alias. The shared copy checks refuse live-vault directory components even with HOME replaced, symlinks within inputs, database paths escaping the copy, and scratch inside an input. Duplicate database contents and overlapping attempt histories are refused when pooling.

The audited copier makes disposable scratch backups. Supplied databases are opened read-only for backup, then the report uses read-only repository connections with `query_only`; it never calls a product writer. The shared database-plus-WAL hashes are checked before/after, including on failure. SQLite's read-only WAL machinery may maintain SHM/empty WAL sidecars, as documented by the shared copier/hash helpers; those are not product-state changes. Tests compare every input file's content with the same companion-file convention. Environment files and credential directories are excluded from scratch copying; environment loading is disabled. Delete `.codex-scratch` after the run.

## Frozen definitions and reading the output

Eligibility precedes policy evaluation. Decision counts partition by recorded propensity kind: exact, deterministic, missing (including learner picks), and unserved. Strata name the recorded design, algorithm version and decision kind. Known code identifiers remain readable; unknown strings and potentially free-text exclusion reasons are HMAC tokens. Every retained AD subject receipt has one disposition; protected/epoch-filtered receipts are counted separately. Assignment, administration, completion, missing forecasts, unique check answers, attempt/session/day counts and current-ledger resolution statuses are distinct quantities. A receipt count is not an independent-outcome count.

`router_outcomes` is counted but never trusted or used: its cache freshness is unverified. Outcomes are read from existing ledgers. The generic forecast resolver's summary is explicitly a **current-grade** summary of receipts issued by the cutoff, not a historical grade reconstruction and not the AD scoring source. AD eligibility and randomized-check resolution retain their current-grade/hold/protection semantics. For the baseline and scoring, the answer's availability is the later of occurrence, receipt, and the latest recorded raw-grade/interpretation timestamp. A later regrade conservatively postpones that label; an older label is never reconstructed from today's value. Mutable corrections without historical timestamps remain a limitation of the existing readers.

### Probability audit

The script imports the objective and R2 mixture functions. Objective mixtures replay frozen support, epsilon, `w`, failed policies and the recorded failure rule. R2 uses the frozen distributions and weights, checking failure redistribution where configured weights and model statuses were recorded. It checks finite normalized distributions, support membership, chosen-action and available candidate probabilities, and seeded uniforms/component/action agreement where recorded. A stop/probe override changes the final action distribution; base and served probabilities stay separate. The ordinary plan logger omits `mixture.pi`, so absence of that redundant field alone is not corruption.

Randomized-check topic inclusion, conditional item choice, and conditional redraw each have separate checks. Frozen day counts permit topic replay and item-probability/uniform checks, but original item identity cannot be replayed without its ordered pool. Redraw identity can be checked from its retained ordered support and uniform; the administration-stage seed counter is not reconstructed. Stop assignments replay their three-arm coin. D21 replays its recorded feasible variants, floor, base version and seeded CDF draw. Unsupported designs, missing fields, and corrupt values are counted rather than certified. Check counts state which tests were possible; a validated probability is not a causal identification claim.

### Prediction audit

- **Model:** `ad_threshold@subject`, the saved vault-conditioned AD posterior predictive. The script calls `adaptive_difficulty.scoring.score_rows` inside its read-only AD operation; it never calls `scoring.rebuild`, posterior replay, or forecasting. It requires a matching presentation, serve-input item revision, versioned snapshot target and hash, event definition, captured categorical distribution, cutoff/source and prior/likelihood/fitted-state provenance. Issue/input times must precede the answer and not follow the serve. Historical receipts without that contract are excluded, not reconstructed. `ad_replay`'s recorded unbounded-at-serve cutoff is accepted with its source/provenance; this does not certify unrecorded historical inputs.
- **Outcome:** that presentation's eligible submitted AD category, success iff category 2. AD's existing assessment, help, first-surface and protection rules apply. Repeats have a named exclusion and no separate effect estimate in v1. All forecasts resolving on one attempt collapse to the earliest valid subject receipt; one answer contributes once.
- **Primary:** completed, administered randomized-check attempts with an eligible exact AD receipt. Completion is not randomized. **Secondary:** other eligible bound presentations satisfying the shared delayed-completion rule since prior LO exposure/practice, explicitly conditional on selection. Unknown delay does not qualify. Missingness is not failure.
- **Baseline:** prequential Jeffreys marginal `(earlier successes + 0.5)/(earlier labels + 1)`. Its history is all eligible primary/secondary cold labels within that copy, whether or not they have a usable forecast. Only labels strictly available before issue count; the same attempt and simultaneous/future labels are excluded. No outcomes from another vault enter its baseline. The half-counts are the explicit reference prior. A past-only last-outcome forecast is a sensitivity comparator; it does not govern the verdict.
- **Scores:** paired baseline-minus-model log loss in nats and Brier loss, with each predictor's calibration totals (n, mean predicted success, observed success and mean losses). Arithmetic and numerical probability clipping use the existing AD scoring functions (`[0.005, 0.995]`); this is the scorer's convention, not an adequacy constant.
- **Uncertainty:** observation-weighted means with calendar-block cluster sandwich standard errors and Student-t critical values with G−1 degrees of freedom. Blocks are anchored on calendar ordinals. A session's observations share its earliest answer block; pooled copies share calendar blocks, so adding copies does not assert they are independent learners. Fewer than two populated blocks, or zero estimated block variance, yields no defensible interval. This is a finite-sample temporal approximation assuming negligible dependence across chosen blocks, not an anytime-valid guarantee. Version tokens and sample counts remain visible. No calibration model is fitted.

**Adequate prediction:** both the declared-block and doubled-block 95% log-loss-difference intervals have strictly positive lower bounds. Only this primary result opens the mixture precision phase. Secondary prediction alone cannot open it.

**Inadequate prediction:** both intervals have strictly negative upper bounds. The saved model predicts worse than this baseline on this subset.

**Insufficient evidence:** absent eligible observations, unavailable uncertainty, intervals spanning/touching zero, or disagreement between block sizes. This is the note's “not established,” not evidence of equality. No Eedi adequacy constants or minimum sample-size target are inherited. The doubled-block sensitivity is an explicit conservative research choice.

### Experiment readiness

After adequate primary prediction, `scores.py` supplies closed-window common-return scores, `weight.py` supplies independent assessment counting, and `tail_data.py` supplies frozen supports, served distributions and generator versions. Unsupported/unvalidated probability records are excluded. Report LLM/numeric importance-weight summaries and ESS, supported-action fraction, unique assessments, closed/scorable windows and exclusions. Mixture scoring uses the existing **policy branch**, conditional on no forced stop override, and its base mixture probabilities. It does not estimate the forced-coin effect. Generator versions get separate precision sections; no overall utility precision is claimed across different generators/objectives.

The planning scale is `(z_.975 + z_.80) × temporal SE`, an approximate two-sided 5% / 80%-power detectable difference in common-return units. Temporal blocks are at least twice the largest recorded window. ESS is a weight-concentration diagnostic, not a correction for overlapping answers, serial dependence, or informative completion. Existing scores use a pooled completion-rate assumption; this report does not turn it into a known observation propensity. A successful next-answer predictor has not validated learning effects, return dynamics, or a rollout world.

D21 and stop counts are reported regardless of prediction verdict:

- **D21:** draws, each chosen arm, uptake, and each extra-vs-none feasible-overlap cohort's assignments and resolved delayed outcomes. `_offer_outcomes(..., delayed_definition=True)` resolves them through the protected material view, restricted to labels available by the analysis cutoff. Pending outcomes remain pending. That reader returns outcome values without answer IDs: `unique_delayed_outcomes` is explicitly null, so these are resolved **draw** counts, not claimed independent labels. Several draws may share a later answer.
- **Stop:** assignments by arm; responses to offered stops; observed session return/minute pairs from the existing `return_rows` reader, cutoff-filtered, with unique-session and pending counts; closed common-return windows, complete-window counts and missing-term reasons. A forced-next assignment need not have a stop response. A missing return is not coded as “never returned.”
- **Count-implied precision:** for two arms with observed counts n1,n0, the worst-case binary difference half-width is `z_.975 / 2 × sqrt(1/n1 + 1/n0)`, null if either count is zero. Assignment-count and resolved-count scales are both shown. These are optimistic independent-binary planning scales, including on the return endpoint; they are not actual intervals for utility, log return gaps or causal effects. Clustering and censoring can only make the candidate experiment harder than those counts suggest.

Pooled counts sum disjoint-copy ledgers. Baselines remain copy-local. Session/day counts in the pooled count tree are sums of per-copy counts; predictive temporal blocks are shared calendar units. Input order has no effect. Identifiers used internally or in strata are HMAC-SHA256 with a deterministic per-run salt derived from the fixed seed and sorted database fingerprints; the salt and raw identifiers are not exported. This provides reproducible pseudonymization, not secrecy from someone possessing the copies and seed.

## Existing AD-surprise gate check

The referenced bug is **H-1** in `refactor-bug-ledger.md`, whose detailed record is `refactor-h1-gate-records.md` (distinct from `refactor-h1.md`, the naming review). The actual per-attempt gate records are:

- `attempt_surprise.gate_diagnostics_json`: `outcome=queued/need_recorded` means fired; `suppressed/not_triggered` means not fired.
- `triggered_actions_json` and `suppressed_actions_json`: action/queue details, not a substitute for a complete gate decision.

`scripts/ad_surprise_kl.py::gate_fired` already reads the correct field and values. No reader change is warranted. The asynchronous `attempt_diagnoses` execution ledger is separate. `followup_run/router.py` also emits `decision_records` of kind `followup_gate` and links `router_decisions` for workflow action selection (insert/wait/lesson/no intervention); these are not the old surprise gate's decision and cannot fill its missing firing history.

H-1 documents that older whole-vault/per-LO rebuilds erased the three attempt-surprise gate columns while diagnoses/tasks survived. The fix preserves surviving records; it cannot reconstruct already-erased historical gate decisions. The new regression explicitly creates a completed diagnosis with a missing gate record and requires `diagnosis_ran=True` alongside `gate_fired=None`. No real vault was opened here, so whether erasure explains each owner's specific attempt remains unverified. A pre-erasure backup is the documented recovery source; no restore is attempted.

## Verification

Only the new explicit test file and ruff are run. Existing assertions are unchanged. Synthetic tests exercise real receipt production/scoring, randomized-check bindings, probability corruption and both mixture designs/coins, strict past-only baselines, all three verdicts, gate-record absence despite execution, no learner text, input content hashes, private output/refusals, pooled counts/order, and the conditional policy phase. There is no live-vault result or behavior-equivalence claim for the new report.

```sh
env -i PATH="$PWD/.venv/bin:$PATH" HOME="$PWD/.codex-scratch/home" CODEX_HOME="$PWD/.codex-scratch/codex" \
  LEARNLOOP_CONFIG_DIR="$PWD/.codex-scratch/cfg" LANG=C.UTF-8 TMPDIR="$PWD/.codex-scratch/tmp" \
  python -m pytest -q -n 1 -p no:cacheprovider tests/test_offline_policy_readiness_script.py
env -i PATH="$PWD/.venv/bin:$PATH" HOME="$PWD/.codex-scratch/home" CODEX_HOME="$PWD/.codex-scratch/codex" \
  LEARNLOOP_CONFIG_DIR="$PWD/.codex-scratch/cfg" LANG=C.UTF-8 TMPDIR="$PWD/.codex-scratch/tmp" \
  ruff check --no-cache scripts/offline_policy_readiness.py tests/test_offline_policy_readiness_script.py
```

Final local validation: `27 passed in 4.70s`; ruff: `All checks passed!`. Early implementation runs exposed AD operation-boundary mistakes and fixture/schema mismatches; those were corrected without loosening assertions. No run was killed. No source commit was made, so the after-source-commit identity-pin rule was not triggered; only the requested new test file was run. The working-tree base/tip is `9e7070f5ad4ef1bcd3fe48aae5feb4b252388f47`; the orchestrator owns committing and any later live-copy run.

## Results


## Run of 2026-12-04 (orchestrator)

Run on fresh backup-API copies of the owner's three vaults (upgraded on the copy to `mvp-0.79`, rollback mode), as
of 2026-12-04, 7-day blocks, seed 20261204. Inputs unchanged. The counts went to the owner and are not tracked.

**Verdict: insufficient evidence, on every copy and pooled.** No randomized cold check has yet been completed with
a stored forecast, so the observation-model check has no observations; the dose arm has no assignments; the stop
coin has a handful. None of the scoping note's candidate experiments is answerable today. The report is the
instrument to rerun as use accumulates: nothing is built on top of it until its verdict changes.
