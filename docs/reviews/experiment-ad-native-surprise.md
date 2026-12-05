# Experiment: does AD-native surprise identify diagnosable misses?

This is an offline measurement, not a product change. The owner’s question: among past misses, does the KL of
adaptive difficulty’s own posterior select attempts where diagnosis later found a confirmed cause or a repair
worked better than stored mastery-based `attempt_surprise.bayesian_surprise`? Do not build a new gate unless
owner-copy results support it. `src/`, configuration defaults, migrations and identity pins are unchanged.

## Running on copies

The orchestrator supplies **backup-API copies** made with `learnloop.db.copies.copy_tree_with_databases`, as in
[difficulty-four-way.md](difficulty-four-way.md). This worker neither accesses owner vaults nor creates those copies.
Use copies at a schema/tag supported by this checkout. The experiment does not migrate or rebuild stored surprise
or diagnosis rows. It replays AD in memory with the copy’s configuration, including its historical-input fallback.

From the checkout root, set `COPY` to one existing copy and `REPORT` to a **new**, private JSON destination outside
all copies. Neither variable is learner content to paste into this record. Run exactly:

```sh
mkdir -p .codex-scratch/{home,codex,cfg,tmp}
env -i PATH="$PWD/.venv/bin:$PATH" \
  HOME="$PWD/.codex-scratch/home" CODEX_HOME="$PWD/.codex-scratch/codex" \
  LEARNLOOP_CONFIG_DIR="$PWD/.codex-scratch/cfg" LANG=C.UTF-8 TMPDIR="$PWD/.codex-scratch/tmp" \
  python scripts/ad_surprise_kl.py "$COPY" --out "$REPORT" --seed 20261204
```

For pooled results, supply all distinct copies **in one invocation**, in the desired vault numbering order:

```sh
env -i PATH="$PWD/.venv/bin:$PATH" \
  HOME="$PWD/.codex-scratch/home" CODEX_HOME="$PWD/.codex-scratch/codex" \
  LEARNLOOP_CONFIG_DIR="$PWD/.codex-scratch/cfg" LANG=C.UTF-8 TMPDIR="$PWD/.codex-scratch/tmp" \
  python scripts/ad_surprise_kl.py "$COPY1" "$COPY2" "$COPY3" --out "$POOLED_REPORT" --seed 20261204
```

Optionally add `--scratch "$SCRATCH"` (an existing directory outside every input). Delete `.codex-scratch` when done.
There is no clock-dependent `--as-of`: labels use everything recorded in the fixed input copy, and AD replays each
attempt’s prefix. Preserve copies and seed for replication. Prefix replays can be quadratic in history length;
this is intended for small offline histories, not serving.

The script imports the four-way copier/hash/output refusal helpers. It retains both forbidden live roots and all
output protections (inside-copy, existing file, symlink, device/stdout aliases, exclusive mode-0600 creation). It
also refuses forbidden directory components even under the wrapper’s substituted HOME, scratch inside a copy,
input symlinks, an absolute/escaping/non-`.sqlite` database path, and duplicate inputs/database contents. Its own
extra copy uses SQLite backup, and `load_environment=False`; `.env`, `.env.*` and `settings.env` are not copied.
Input main+WAL hashes must match afterwards, including on exceptions. As with four-way, SHM is excluded and absent
and empty WAL are equivalent. No model clients, sockets, network, or GUI are used. All runtime writes go to scratch
and the new report; no input database content is written. A SQLite read-only backup can create WAL/SHM bookkeeping
files, the same limitation as the shared copier; tests also check every synthetic input file’s content.

## Posterior and scores

AD stores a Gaussian bank indexed by discrete hyperparameter grid point H, with learned mixture weights. The
subject view’s item-conditioned latent eta is the linear projection `View.prediction` reads: subject ability,
capability, weighted facets/cells, loadings, feature and signal coefficients, with the attempt’s warmth held fixed.
This is not just one facet’s coordinate and not the LO-only serving view. At some tags, selected serving forecasts
use the LO view; this experiment deliberately fixes the subject view, as the four-way prefix arm does.

For every event-stream attempt, replay its prefix with `adaptive_difficulty.replay.run` in AD’s own order, including
claims and reading opportunities; then call production `replay.update_attempt` on a disposable view. Read its
`UpdateRecord.prior_mean/prior_var/post_mean/post_var` and the bank’s before/after grid weights. Those moments bound
the **observation**: after virtual coordinates are materialised and drift propagated, before practice learning.
Learning and drift are not evidence surprise and do not enter the KL. They still enter subsequent prefix states
through AD’s ordinary replay. A skipped update with an available item spec has KL zero; an unavailable spec/attempt
has missing scores, not zero. Rating/timing joint updates are refused: their rank is not one.

The measured distribution is **joint (H, eta)**, not the marginal Gaussian mixture over eta. For the rank-one
observation, its joint KL also equals that of the full Gaussian bank conditional on H (the unchanged orthogonal
conditional cancels). This is the same convention as production `replay.observation_kl`. For P and Q:

```
KL(P || Q) = sum_h wP_h log(wP_h / wQ_h)
             + sum_h wP_h / 2 * [log(vQ_h / vP_h) + (vP_h + (mP_h-mQ_h)^2)/vQ_h - 1]
```

The five arms, larger meaning more surprising:

1. **Stored surprise:** exactly `attempt_surprise.bayesian_surprise`, not replayed. H3’s AD forecast changes
   predictive surprise/direction, while this column remains KL of the mastery update (see
   [algorithm-mvp-0.71.md](algorithm-mvp-0.71.md) and [refactor-h3-h6-design.md](refactor-h3-h6-design.md)).
2. **KL(post || prior)** in nats.
3. **KL(prior || post)** in nats.
4. **Variance-normalised KL:** arm 2 divided by the prior mixture variance of eta, including between-grid variance,
   with a `1e-12` floor. This is an exploratory scale adjustment, not another KL; KL itself is already invariant to
   common affine reparameterisation. The normalised score is not. It specifically tests whether a broad prior is
   driving the ranking in short histories; it is not claimed to remove all sample-size effects.
5. **Binary surprisal:** `-log p(outcome)` under the subject view’s pre-attempt `predict(...).p_bar=P(Y=2)`.
   AD’s resolved category defines unassisted success when present. For an excluded repeat with no category,
   the fallback is recorded correctness >= .8, no hints/priming, and independent/probe/exam attempt type.
   Other excluded types or missing correctness are unscorable. Probability has a `1e-12` floor.
   As in four-way, prediction is read before the attempt’s drift; the KL’s observation prior is after drift.
   This is binary success surprisal, not ordinal-category log loss.

The input may contain current reconstructed item specs, current regrades and rebuilt surprise projections. This
is a retrospective replay at this checkout’s code, not a guarantee that every score is what a historical live
system could have seen. No result substitutes for a prospectively recorded evaluation.

## Misses, gate records and outcomes

A **MISS** is a practice attempt with non-null `correctness < .8`, AD’s success threshold. Partial scores and
assisted failures count; null grades do not. Every attempt is scored in memory, but statistics discriminate misses.

The observed follow-up gate flag comes only from `attempt_surprise.gate_diagnostics_json.outcome`:
`queued` or `need_recorded` = fired; `suppressed` or `not_triggered` = not fired; missing/unrecognised = unknown.
`need_recorded` means the gate asked for follow-up but lacked a surface; it is not proof of delivery. No static
surprise threshold is used to invent a historical flag: today’s gate has other signals, quantile thresholds,
suppression, manual override and a score mode. This follow-up gate is also **not identical to the async diagnoser**.
The report counts diagnoses without a recorded fired gate. Old gate inputs can differ from today’s stored score.

Labels are conservative and may overlap:

| Label | Exact stored evidence |
|---|---|
| L1 | A `causal_hypotheses` version for the attempt has `evidence_json.learner_confirmation.report_id` pointing to a later `causal_attribution_reports` row with `response=believed_candidate` for that attempt; OR the latest `hypothesis_marks` row per attempt and stable hypothesis key is `my_gap` on a concrete hypothesis belonging to that attempt, later than it; OR latest `diagnosis_adjudications` for the attempt is later, `correct`, non-abstaining, and a stored causal hypothesis exists. |
| L2 | An episode or consumed `cold_retry` task links the source attempt (direct task `source_attempt_id`, or diagnosis `case_ref` to `causal_hypotheses.attempt_id`) to a successful cold attempt. Require `causal_cold_verifications.success=1`, matching source or cited hypothesis, different surface families, same learning-object ID, later than source and episode/task creation, and at/after task `not_before`. The cold attempt must be independent/probe/exam, correctness >= .8, unprimed and without hints. If an episode has a cold task, task consumption/timing checks cannot be bypassed through its episode link. |
| L0 | The latest live `attempt_diagnoses` row is completed; its parseable `proposal_json` explicitly has empty `event_diagnoses`, `repair_suggestions`, `pattern_claims`, `prerequisite_gap_hypotheses`; and there is no causal hypothesis, linked repair or positive label. Abstentions alone may exist. |
| LU | No live executed diagnosis (`completed`, `failed`, `validation_rejected`), causal hypothesis, linked repair or positive confirmation. Skipped jobs and shadow runs do not count as executed live diagnosis. Never negative. |
| LX | Diagnosis evidence exists, but none of the above determines an outcome: failed/rejected run, nonempty proposal without confirmation, malformed/legacy proposal, or unverified/pending/failed repair. Never negative. |

Positive evidence takes precedence. Counts report disjoint `L1`, `L2`, `L1+L2`, `L0`, `LU`, `LX`, plus inclusive
L1/L2 and confirmation-channel counts. “Validated” hypothesis status alone does not confirm a cause: the product
can append explicit learner confirmation while the hypothesis status remains `candidate`. A later cleared learner
mark retracts that mark; L1’s historical report channel means “ever explicitly confirmed,” not permanently true.

Ambiguities matter: learner marks/reports are opinions, not independent truth; adjudication confirms a diagnosis,
not necessarily each of its hypotheses; L0 is an absence of actionable findings, not proof of no cause. L2’s target
is an LO, not an identical item (cold verification intentionally uses a different surface). A successful retry is
an association, not a causal treatment effect. Legacy `completed` episodes without authoritative cold verification,
misconception cases without a direct source link, free-text repair claims, and nonempty abstaining proposals are
not promoted to positive/negative ground truth. Pending opportunities are censored. Different follow-up duration
can determine whether a confirmation has yet arrived. Missing old tables yield missing evidence, not invented labels.

## Statistics and privacy

Per vault and pooled (attempt-weighted, not a mean of vault metrics): counts, missing scores, AUROC and average
precision for **L1-or-L2 versus L0**, Spearman correlations over pairwise available miss scores, and top-k overlap.
AUROC averages ties; AP groups identical thresholds rather than imposing a favourable tie order. Primary metrics
use the **same complete-score labelled cohort** for all five arms. No metric is reported for a cohort missing either
class. This avoids mistaking differences in score availability for differences in discrimination.

Intervals are seeded percentile 95% intervals from 2,000 ordinary attempt bootstrap draws. One-class draws are
skipped, with valid-draw counts shown. All arms share draws; paired differences from stored surprise and their
intervals are in JSON. These are descriptive intervals, not a correction for within-learner dependence, multiple
comparisons or censoring. Pooled intervals also resample attempts, not vaults.

The budget is the observed recorded firing rate `sent/(sent+not_sent)`, not a re-evaluation under today’s config.
Apply it to the common-score, known-gate miss cohort, rounding `rate*N` half up. Each score’s top-k reports overlap
with stored-surprise top-k and the recorded sent set, observed confirmed causes, L0 and unknown-yield selections.
Unknown gate rows cannot define a budget. Missing gate history can therefore make this analysis unavailable even
when diagnosis labels exist. The JSON and stdout show counts and KL distributions for sent, not sent and unknown.

**Selection bias (also printed in the report): labels exist primarily where the old gate fired. Separation is
measured on a censored sample. Manual/async diagnosis can also label misses. LU and LX are never negative.**
A newly selected unlabelled miss has unknown yield. Observed confirmed-cause counts are lower bounds, not estimates
of what a new policy would discover. No propensity correction is possible without an appropriate observation model.

Only aggregate counts/statistics and fixed definitions leave memory. There are **no per-attempt output records**,
question/answer text, titles, learner IDs, content paths or input hash filenames. Internal item/attempt keys use
HMAC-SHA256 with a run salt derived from the seed and input database fingerprints; this preserves determinism and
breaks score ties independently of learner text. Neither keys nor salt are exported. The seed is not a cryptographic
secret and aggregate output is not a differential-privacy guarantee. Vaults are numbered by argument order.

## Interpretation

A positive result is consistent improvement across vaults in AUROC/AP and observed confirmed-cause yield at the same
budget, with paired intervals suggesting a material advantage, not just a better point estimate in a tiny sample.
Compare both KL directions, the normalised arm and plain surprisal before attributing an improvement to posterior
updating. Check missingness, LU/LX, learner-only confirmations and whether the advantage depends on a few early
updates with wide priors. This would justify an owner decision about further validation, not an automatic gate change.

A negative result (no improvement, worse equal-budget yield, or unstable comparisons) means keep the product as-is.
Too few L0/positive labels, missing gate records or broad intervals means **inconclusive**, not equivalence or proof
that AD surprise cannot help. Prospective sampling beyond the old gate is needed to estimate uncensored yield.

## Verification

Synthetic vaults use `tests.difficulty_replay_helpers.build_vault`, which is built from `tests/helpers.py`.
The new test file checks production KL-trace agreement, production prefix-forecast agreement, zero updates/repeats,
positive moved posteriors, analytic KL directions, precise labels, gate history, tie-aware metrics, seeded paired
bootstrap, unknown-label exclusion, pooled counts, privacy, deterministic output, input file preservation and refusals.
Model client factories are forbidden during the synthetic measurement.

Run only the new file and new Python files:

```sh
env -i PATH="$PWD/.venv/bin:$PATH" HOME="$PWD/.codex-scratch/home" CODEX_HOME="$PWD/.codex-scratch/codex" \
  LEARNLOOP_CONFIG_DIR="$PWD/.codex-scratch/cfg" LANG=C.UTF-8 TMPDIR="$PWD/.codex-scratch/tmp" \
  python -m pytest -q -n 1 -p no:cacheprovider tests/test_ad_surprise_kl_script.py
env -i PATH="$PWD/.venv/bin:$PATH" HOME="$PWD/.codex-scratch/home" CODEX_HOME="$PWD/.codex-scratch/codex" \
  LEARNLOOP_CONFIG_DIR="$PWD/.codex-scratch/cfg" LANG=C.UTF-8 TMPDIR="$PWD/.codex-scratch/tmp" \
  ruff check --no-cache scripts/ad_surprise_kl.py tests/test_ad_surprise_kl_script.py
```

No existing assertion is changed. The new experiment’s copy guard closes the wrapper-HOME refusal gap recorded as
ADKL-1 in [the bug ledger](refactor-bug-ledger.md); the shared script is unchanged. No product behaviour claim depends
on re-running the product suite: the diff contains only this experiment, its tests and review documentation.

Worker verification: the final command above reported `20 passed in 3.41s`; Ruff reported `All checks passed!`.
The initial test run caught two test-construction mistakes (the trace accessor and factor fixture columns), both
corrected without weakening assertions. No product/identity test files were run, as requested; no commits were made.

## Owner-copy results — orchestrator to fill

Not run by the worker. Fill counts/statistics only after the above wrapper succeeds on the owner’s copies.

- Checkout revision, copy schema/tag and seed:
- Per-vault L1 / L2 / overlap / L0 / LU / LX, score coverage and common-cohort sizes:
- Recorded old gate sent / not sent / unknown; AD-KL distributions in each group:
- AUROC/AP and paired differences with intervals, per vault and pooled:
- Rank correlations; equal-budget overlap, observed causes and unknown yield:
- Whether results depend on learner-confirmation channel or broad early priors:
- Input hashes unchanged; missingness/legacy limitations:
- Conclusion: positive / negative / inconclusive; owner’s next decision:

### Run of 2026-12-04 (orchestrator)

Run on fresh backup-API copies of the owner's three vaults, each upgraded on the copy to `mvp-0.79`, pooled, seed
20261204. The input databases' hashes matched before and after. The numbers went to the owner and are not tracked.

**Outcome: the question cannot be answered from the data that exists.** No miss carries a negative label (a
completed diagnosis that found nothing), so no score can be ranked against another: every AUROC and average
precision is undefined. Confirmed causes are few, most misses never had a diagnosis, and for no miss could the script
recover whether the old gate sent it. Nothing is built in the product on this result.

Two follow-ups before a rerun is worth it: (1) check whether the gate's per-attempt record is really absent for
these attempts or whether the script reads the wrong place (the count of diagnoses that ran without a recorded
"sent" suggests the second for some); (2) the label for "diagnosis found nothing" needs enough rows, which only
more use, or a deliberate sample of diagnoses on low-surprise misses, can supply.
