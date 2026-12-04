**Offline policy discovery scoping study**

Source inspection at `bbecc8da7b`. No files changed, tests run, network access, model calls, or artifacts written. No learner vault was inspected; all volume estimates below are scenarios, not measured counts. Paths are repository-relative.

**Recommendation:** retain the harness and extend its reporting boundary. It can support offline policy discovery, but it is not currently a simulator of LearnLoop’s learning process. Its strongest reusable parts are exact outcome binding, forecast scoring, reproducible policy comparisons, and sensitivity across competing worlds.

The first experiment should be a **cold-outcome prediction and identification audit**, followed—only if that passes—by a small comparison of the router’s already logged policies. A plausible result this week is “insufficient identifiable outcomes,” accompanied by precise counts explaining why. Producing that result is more valuable than finding an apparently optimal policy in the Eedi world.

### 1. Inventory: what is actually retained

The package currently contains **10,525 lines**, including `__init__.py`, rather than approximately 9,500. K9.16 explicitly retained the offline harness, live valuation functions, nine VOI sites, and calibration reports while removing causal shadow selection (`docs/reviews/refactor-k9.16.md:5`).

In the following table, module paths are under `src/learnloop/evsi_calibration/`.

| Module | Inputs → work → outputs | Reuse assessment |
|---|---|---|
| `artifacts.py` | Path and text → temporary sibling, flush/fsync, atomic replacement → durable artifact (`:19`). | Reusable unchanged for a future authorized artifact-writing workflow. Unnecessary for a counts-only stdout report. |
| `compare.py` | Two stored single-family reports → compare cells, bound attribution, headline claims, rankings → structured comparison and Markdown (`:1`, `:1347`, `:1416`). | Historical-study-specific. Generic traversal/rendering ideas are reusable; its claim catalog and count-bound interpretation are not a general policy evaluator. |
| `eedi.py` | Local Eedi files → question bank, misconception labels, response arrays, subject mappings, optional timestamps → `EediBank`, `NeuripsResponses` (`:111`, `:272`). | Useful external benchmark adapter; not a vault adapter. Loading can write `.npz` caches when `cache_dir` is supplied (`:293`). |
| `experiments.py` | Bank, fitted response model, settings → policy comparisons, strength/stakes regimes, parameter sweeps, unresolved-cost study → report and recommendations (`:1`, `:244`, `:486`). | Reusable orchestration pattern. Experiment definitions and recommendations are EVSI-specific. |
| `families.py` | Eedi bank and fitted families → truth-state samplers, response distributions, decision-relevant needs, transitions, calibrated system models → `FamilyModel`/`ScenarioModel` implementations (`:1`, `:121`, `:190`, `:813`). | Useful world interface and structural-sensitivity pattern. Concrete families require substantial adaptation for a vault. |
| `family_data.py` | Eedi responses and selected triples → aligned triple/subject datasets with student splits → `TripleData`, `SubjectData` (`:1`, `:170`, `:213`). | Eedi-specific preprocessing. Its student split cannot serve as an n=1 temporal split. |
| `family_fit.py` | Those datasets/settings → fit LCA, CDM, NRM, LTA and marginal baseline; held-out scoring → `FamilyFits`, validation statistics (`:1`, `:851`, `:892`). | Reusable statistical components, not an appropriate full model to fit to 100–300 attempts. Existing validation predicts an answer using other answers in a triple; that is not a prospective decision-time validation task. |
| `forecast_report.py` | `forecast_receipts`, optionally `voi_forecasts`, and linked ledgers → exact resolution, censoring, current-grade interpretation → resolved rows and calibration summaries (`:1`, `:839`, `:851`). | High-value reuse. Extend adapters rather than inventing another “next attempt” join. Not every forecast kind is covered by this report. |
| `live_report.py` | VOI receipts, router/probe/follow-up ledgers, vault contracts, independent later evidence → administered outcome/truth joins → calibration, information, action-change, conditional regret statistics (`:1`, `:955`). | High-value reuse for diagnostic forecasts. Its causal-truth and regret outputs require independent evidence; repair success is deliberately separate from truth. |
| `metrics.py` | Simulated check/episode records → calibration, information, action-change, cost/regret summaries, paired differences → statistics and intervals (`:40`, `:217`, `:236`). | Scoring arithmetic is reusable. Record types, cost objective, and learner-cluster bootstrap need adaptation. With one real learner, bootstrapping learner IDs provides no useful uncertainty (`:19`). |
| `multifamily.py` | Bank, fitted families, study settings → rotated truth/system families, regimes, ablations, count-learning streams → agreement, rankings, regret, recommendations (`:1`, `:435`, `:975`). | Strong research pattern: expose model-dependent conclusions. Existing grids and “supported” criteria belong to the old study. |
| `multisim.py` | Family world and policies → diagnostic episodes with possibly multiple needs and changing latent state → check/episode records (`:1`, `:187`, `:369`). | Better simulation extension point than the single-family loop, but still diagnostic rather than session/goal simulation. |
| `policies.py` | `EpisodeState` and `PolicySettings` → select one check or stop → `Decision`, chosen question, reason, ranking, optional EVSI values (`:112`, `:153`, `:165`, `:550`). | Useful diagnostic policy interface and ablation machinery. General router policies are not expressed here. |
| `response_fit.py` | Eedi response co-selection patterns → select misconception triples, three-class EM, persistence and uncertainty estimates → `ResponseFit` with subject/pooled parameters (`:1`, `:415`, `:454`). | Benchmark-specific. Persistence associations under ordinary teaching do not identify the effect of withholding repair. |
| `simulate.py` | Scenarios, learner draws, policies/settings → trigger an episode at an error, update belief after all preceding answers, run checks and choose terminal repair → `SimulationRun` (`:1`, `:185`, `:352`). | Reuse common random numbers and paired execution. Replace endpoint/reward and state transition semantics for product policy discovery. |
| `world.py` | Eedi bank and response fit → subject scenarios, priors, true learners, hand-set/fitted system likelihoods → categorical answers and diagnostic truth (`:1`, `:107`, `:281`). | A useful diagnostic benchmark, not the learner’s vault world. |

These modules are not simply dead code. The CLI still reaches simulation, comparison, multisim, and calibration (`src/learnloop/cli/evsi.py:37`, `:121`, `:165`, `:275`). `forecast_report` also serves diagnosis and teacher reporting (`src/learnloop/cli/diagnosis.py:289`; `src/learnloop/teacher/report.py:253`). The package’s “Only the CLI imports it” comment is therefore stale (`src/learnloop/evsi_calibration/__init__.py:29`).

What is dead is the **retired causal-shadow producer and its report branch**, not the entire calibration system. Historical report comparison remains runnable but has little direct value for new policy questions.

**What `policies.py` already expresses.** It supports EVSI, EIG, incumbent stopping, caps-only, random checks, maximum entropy, EVSI without flip abstention, EIG without the completion gate, and up-to-three-check lookahead. It also expresses the historical VOI successor/proposed package, leave-one-out ablations, and a top-value serving variant (`policies.py:47`, `:95`). Settings expose costs, robustness, ensemble size, candidate limits, completion-gate behavior, and optional count bounds (`:112`).

The action is **measure this question or stop diagnostic measurement**. “Stop” does not mean ending a learning session. The terminal repair is subsequently chosen by the loss table. Expressing mixture weights, lesson offers, stop offers, check-frequency policies, return behavior, or goal-date utility directly in this interface was **not found**.

**What the world models.**

- Four-option answers, misconception-linked distractors, slip/false-alarm behavior, subject pooling, item variation, and Bayesian diagnostic updates.
- Multiple simultaneous needs in CDM; continuous traits in NRM; observational within/between-session transitions in LTA. `lta_reveal` is explicitly a stress variant, not a fitted intervention effect (`families.py:23`).
- Simulated knowledge of latent truth, enabling regret calculations unavailable from ordinary vault outcomes.
- Constant check/repair cost assumptions and unresolved-need penalties. The reported `total_minutes` is check cost plus terminal loss, not a measured full learning trajectory (`simulate.py:294`; `multisim.py:170`).

It does **not** model goal-date cold performance, item-specific forgetting over a calendar, rising session attention price, return/abandonment, learner uptake, free-text grading error, evolving candidate generation, or causally identified learning effects of different teaching actions. LTA’s transitions do not fill these gaps.

The product objective instead values cold performance at dated and undated uses minus integrated active-minute cost; information matters through subsequent decisions (`docs/specs/spec_router_objective_v1.md:65`, `:106`). The implemented attention price rises with session minutes (`src/learnloop/router_objective/price.py:1`). A minutes-per-diagnosis winner cannot be called a product-policy winner.

**External data.** The code reads owner-supplied Eedi 2024 `train.csv` and `misconception_mapping.csv`; this release supplies labeled questions but no student responses. Eedi NeurIPS 2020 supplies responses and optional answer times, without those misconception labels. Subject taxonomy transfers fitted parameters between releases (`eedi.py:1`, `:111`, `:272`). The loaders do not fetch data. Local availability of these datasets was not established, and they are unnecessary for the first vault experiment.

### 2. Logged data available for off-policy work

A seed establishes reproducibility. It does not, by itself, establish an action’s propensity or support for a counterfactual.

The principal receipt is `router_decisions`: `decision_kind`, `policy`, `algorithm_version`, `design`, `seed`, `candidates_json`, `exclusions_json`, `chosen_ref`, `propensity`, `propensity_kind`, mixture/model JSON, and `detail_json`. It distinguishes exact, deterministic, learner-selected, and unserved decisions (`migrations/181_router_decisions.sql:13`). Later migrations extend decision kinds.

`router_objective_traces` adds `decision_id`, `decision_state_id`, `session_minutes`, `remembered_minutes`, `kappa0`, `w`, `numeric_ref`, `propensity`, `window_closes_at`, and `trace_json`. The JSON freezes candidate values, both policies, mixture details, evaluation targets, and versions (`migrations/246_router_objective_traces.sql:24`). `decision_state_receipts.state_z` contains compressed decision-time beliefs and context (`migrations/243_router_objective_receipts.sql:134`).

For volume intuition only, assume 100–300 attempts spread over 20–60 active days and approximately 20–100 sessions. Block size, Reader use, disabled logging, and algorithm history can make actual counts very different—including zero.

| Decision/randomization | Actions and logged probability | Observable outcome and delay | Plausible volume under that scenario |
|---|---|---|---|
| **Objective router mixture** | Top-k feasible reversible blocks/actions, including stop where supported. `router_decisions` fields above; `router_objective_traces.trace_json` stores policies and `mixing.mu`. Base mixture is `(1−kε)[wπL+(1−w)πQ]+ε`, after recorded failure redistribution (`router_objective/mix.py:1`, `:143`). | Offer uptake/skipping and block completion immediately; return at next session; cold performance when checks/imports resolve. Objective comparison waits for the frozen window, default 14 days (`router_objective/weight.py:49`). | Tens to a few hundred decisions; fewer disagreements, completed windows, and distinct cold outcomes. |
| **Earlier R2 model mixture** | Staged, Decider, and LLM distributions over supported candidates; marginal action probability, not sampled component probability. Same router columns, `mixture_weights_json`, `model_distributions_json`, `detail_json` (`router/mixture.py:1`). | Linked attempt/offer outcomes, subsequent cold outcome. | Historical subset of router decisions; potentially zero. Do not pool silently with the objective mixture. |
| **Stop coin** | `offer_stop`, `present_next`, `policy`; probabilities `p,p,1−2p`. `policy_experiment_assignments`: `experiment_id='ro5_stop_coin:v1'`, `unit_id`, `variant`, `propensity`, `seed`, `draw`, `candidate_refs_json`, `detail_json`. Final served-action probability also belongs to router/trace records (`router_objective/assignments.py:53`; `stop_coin.py:3`). | `session_receipts.kind='stop_response'/'end'`, `stop_decision_id`, `end_reason`; active minutes, then next return; later cold outcomes. Acceptance is downstream of the randomized offer. | Zero to hundreds of eligible boundaries. At the current 0.05 seed, 100 boundaries yield roughly five forced stops and five forced-next assignments—not 100 contrasts. |
| **Probe coin and randomized interrupt choices** | Insert/ask probe versus policy continuation and other supported interrupt actions. Assignment `experiment_id='g2_probe_coin:v1'`; same assignment columns. Final probability combines forced-probe and mixture probabilities (`router_objective/probe_coin.py:73`, `:120`; `daily_plan/objective_chooser.py:1617`). | Probe presentation/attempt, workflow binding, immediate answer; later target cold outcome. | Usually a subset of misses: zero to tens of opportunities, possibly more. |
| **Open misconception pick** | Leave factor open versus resolve it; `experiment_id='ro5_open_pick:v1'`. Actual `unit_id` is **factor ID**, despite the assignment-module overview mentioning a report; report ID is in `detail_json`. Probabilities are share and its complement (`router_objective/picks.py:41`). | Subsequent probe administration/completion, repair targeting, later performance. Probe agreement is observed only among probed factors. | Zero to tens of picked factors; at 0.1 share, often only a few open assignments. |
| **Randomized cold checks** | Embedded mode samples `k` topics without replacement: topic inclusion probability `k/N`; numeric-rate mode samples each topic with probability `ρ`. Assignment `experiment_id='ro5_randomized_check:v1'`: one day row plus slot rows. Detail stores `r`, `item_id`, `item_u`, `item_propensity`; `attention_block_events` `item_planned` detail stores administration and `ro5_check` (`router_objective/checks.py:133`, `:229`). | Bound unassisted-success label on completion; administration, skipping, exclusion, and nonreturn are separately observable. Typically same-day answer, but missingness persists. | About one day row and one assigned slot per active day at the default: roughly 20–60 slots, fewer completed labels. |
| **Cold-check item redraw** | Conditional uniform replacement among the actual administration pool. `attention_block_events.detail_json` → `ro5_check.redraw`: `candidate_ids`, `u`, `conditional_propensity`, original/replacement IDs (`checks.py:324`). | Same bound check outcome. | Subset of check slots. Historical redraw support/probability may be unavailable. |
| **Standalone lesson suggestion** | Joint action is **target plus show/no-show**. `router_decisions.decision_kind='lesson_suggestion'`; `detail_json` includes `shown`, `drawn_ref`, `pi_drawn`, `arm_propensity`, `target_scope`, target design. Row propensity is `P(target)P(arm|target)`, not aggregate `p_no_card` (`daily_plan/lesson_suggestion.py:574`). | `router_suggestion_responses`: response, candidate, lesson ID, response time; then lesson outcomes and later target cold performance. No-show also needs follow-up on its frozen target. | At most one eligible draw per local day on this path: zero to 20–60. Newer objective lesson offers use router block decisions instead (`lesson_suggestion.py:519`). |
| **D21 Reader dose offer** | `none`, `extra_worked_example`, `extra_question`, restricted to feasible content. `ad_dose_offers` draw rows store feasible/infeasible JSON, floor, all `propensities_json`, seed, `u`, `chosen_variant`, `forecast_p`, detail. Later rows link via `draw_id` (`migrations/214_adaptive_difficulty_serving.sql:112`). | Delivered/taken/dismissed immediately; first qualifying delayed unassisted outcome on target LOs, at least a day under the current delayed definition (`adaptive_difficulty/report.py:398`). | Not inferable from attempt count: zero to hundreds of eligible Reader boundaries. Current floor is 0.10 per feasible extra; 100 fully supported draws imply about ten assignments per extra. |
| **AD item serving / commissioning** | Items in serve support, or commission feature points. `ad_selections`: `kind`, `support_json` with per-candidate propensity and scores, `excluded_json`, `seed`, `u`, `propensity`, `router_propensity`, `pair_propensity`, chosen item/point, versions (`migrations/214_adaptive_difficulty_serving.sql:17`). | Serve: bound immediate attempt and later outcomes. Commission: generation/landing first, possibly never served; no immediate learner outcome. | Serve rows roughly presentation scale, around 100–300 plus skipped/unanswered work; commissions additional. Cold outcomes much fewer. |
| **Scheduler exploration / staged ties** | `scheduler_slate_candidates.selection_propensity`, `propensity_kind`, `exploration_flag`, `selection_temperature`; slate context/config and offer receipts. Within-block EVSI can randomize only near-tied candidates and persist an assignment (`migrations/011_training_dataset_logging.sql:26`; `migrations/161_collection_contract.sql:1`; `scheduling/staged_policy.py:600`). | Exact scheduler candidate → attempt; subsequent retention/transfer labels and router cold outcome. | Tens/hundreds of slates; candidate rows can be thousands without adding independent outcomes. Tied randomized choices are a subset. |
| **Delayed-check tied item selection** | Uniform among exact ties for predicted success nearest the target band. Receipt contains `tied`, `n`, `propensity=1/n`, `seed`, `draw`, `chosen` (`delayed_checks.py:140`). Measurement path stores `decision_measurement_events.pick_json`; teacher path places pick details in commitment/check-related receipts (`daily_plan/measurement.py:337`; `teacher/delayed.py:262`). | Delayed scheduled attempt, correctness and exposure/coldness status; days later or censored. | Zero to tens of checks; fewer nontrivial ties. No support for arbitrary alternative items or dates. |
| **Forecast-history rung sampling** | `ad_history_forecast_draws`: H0/H1/H2 sampled with recorded `propensity`, all `propensities_json`, seed, `u`; H3 anchor always included (`migrations/245_history_forecaster.sql:19`). | Saved forecast quality on later matched outcomes, generally within the resolver’s 30-day range. | Up to eligible-presentation scale, with fewer resolved pairs. This randomizes forecast computation, not teaching. |
| **Numeric rollout draws** | Seeded Monte Carlo used to estimate values before an argmax; the final draw count can depend on refinement time (`daily_plan/objective_chooser.py:16`; `router_objective/check_replay.py:10`). | Reproducible valuation where a sufficient payload exists. | Associated with numeric decisions. **No action propensity follows from this seed.** |

The seed families in `tests/pinned_draws.py:32` are an entry-point inventory, not proof that all resulting decisions have causal overlap.

**Outcome joins worth preserving.** `router_outcomes` provides `action_status`, `action_attempt_id`, `r_next_*`, `r_cold_*`, and coldness covariates (`migrations/181_router_decisions.sql:110`). It is derived and can lag the ledgers. `router_objective/trajectory.py:1` documents presentation, block, scheduler, binding, rejection, and return links. For the proposed read-only analysis, resolve from ledgers or verify cache provenance; do not run rebuild.

**Decisions without usable alternative-action propensity.**

- Learner picks, overrides, lesson acceptance, self-initiated reading, and actual stopping are not randomized behavior. Router learner picks explicitly have `propensity_kind='none'`.
- Deterministic staged choices, irreversible decisions, and single-option supports have probability one for the chosen action and zero for alternatives.
- EIG/EVSI ranking, robust ensemble sampling, deterministic completion/value gates, most check dates, candidate generation, and prefilter exclusions do not acquire alternative-action propensities from a seed or a score.
- `voi_forecasts` has forecast/value/provenance fields, not a universal action-propensity column (`migrations/184_voi_forecasts.sql:12`). Some sites link to randomized router decisions; others do not.
- Unknown AD router propensities remain NULL after EPp’s repair; old apparent `1.0` values need version-aware treatment. Historical redraws were not backfilled (`docs/reviews/epp-c-receipt-repairs.md:8`, `:35`).
- Generic reversible/commitment randomization functions exist, but production callers of `micro_randomize` and `commitment_parallel_assign` were **not found** in the inspected source.

For unsupported alternatives, existing logs cannot provide design-based off-policy estimates. Simulation can produce conditional projections, not recover identification.

### 3. Candidate experiments, ranked by value over cost

Use the product’s frozen objective and target population. Report cold outcomes and minutes separately alongside net utility; do not optimize a ratio that can reward doing almost nothing.

For scale, with independent binary outcomes and balanced arms, a worst-case 95% interval for a difference has half-width approximately `1.96/√N`: **0.20 at N=100; 0.11 at N=300**. An approximate 80%-power requirement is `N≈7.84/δ²`: about **196 observations for a 20-point effect**, or **784 for ten points**. These are optimistic: one learner’s repeated outcomes, unequal propensities, censoring, and overlapping windows reduce information.

Use distinct outcomes and temporal clusters, not receipt count. Report importance-weight effective sample size, maximum weight, and concentration by session/day. Effective sample size alone does not correct serial dependence.

**1. Restricted router-mixture comparison, preceded by the prediction audit.**

- **Question:** Would changing the learned LLM/numeric mixture improve cold-performance utility after one recommendation, followed by the evolving live router?
- **Method:** Logged-policy IPS, then temporally cross-fitted DR only if an outcome model passes held-out validation. Compare policies already recorded on the same support; no new LLM proposals. Start with their contrast rather than a large contextual policy search.
- **Existing foundation:** `router_objective/weight.py:8` already defines an importance-weighted contrast; `scores.py:1` constructs the common return; `tail_data.py:3` reads versioned supports, served distributions, values, and transitions. Extend these rather than duplicating them inside EVSI.
- **Build:** Proposed `evsi_calibration/vault_data.py` (~250–400 lines), `offline_metrics.py` (~200–300), `policy_report.py` (~200–350), thin CLI entry (~50). The cheapest audit subset is smaller, specified below. Estimates exclude meaningful verification fixtures.
- **Minimum useful data:** Enough **closed, policy-disagreement windows** with independent cold outcomes and overlap, not merely 200 decisions. Existing weight uncertainty uses consecutive `2B`-day bins and remains at its prior with fewer than two populated bins (`weight.py:21`); two bins still do not make a convincing discovery study. Expect months, not a dense week, for modest utility differences.
- **Decisive result:** A preregistered contrast has a temporal uncertainty interval on the same side of zero under reasonable missing-outcome sensitivity, without one day or rare action determining the sign. Predictive accuracy alone is not decisive.
- **Product route:** Update the existing posterior over policy advantage and resulting `w`, preserving seeded prior and exploration support. Any changed estimator or serving rule gets a successor algorithm tag. No automatically installed offline winner.

**2. D21: the value of one extra Reader offer.**

- **Question:** Would a different probability of offering one extra example or question improve later unassisted performance for its attention cost?
- **Method:** Offer-level intention-to-treat IPS; optionally DR with a small pre-draw outcome model. Compare only opportunities where the contrasted variants were feasible. Do not compare takers with non-takers.
- **Existing foundation:** Draws already precede display; `adaptive_difficulty/report.py:398` resolves delayed outcomes, and `dose_report.py:173` computes Horvitz–Thompson contrasts.
- **Build:** Proposed `dose_policy.py` (~200–350 lines) plus shared data/uncertainty adapter (~150–250). Review existing inference before reuse: the current routine drops pending outcomes and gives normal intervals over rows; its confidence-sequence ranges depend on the realized arm (`dose_report.py:177`). Those properties are not sufficient for the proposed sequential, censored analysis.
- **Minimum useful data:** With probabilities 0.1 versus 0.8, the approximate binary contrast half-width is `3.29/√N`: **0.33 at 100**, **0.19 at 300** fully observed eligible opportunities. Roughly **550** independent opportunities are needed for 80% power at a 20-point effect under that allocation, before missingness.
- **Decisive result:** Positive delayed benefit net of the logged attention price, with adequate overlap, observed costs, and sensitivity to action-dependent follow-up. A clear increase in uptake alone is not a learning result.
- **Product route:** A posterior offer-effect parameter, seeded from the documented dose prior, drives offer probabilities under the existing feasibility/friction rules. Serving changes receive an algorithm tag. Do not turn the report’s best-looking dose count into a fixed constant.

**3. Stop-offer policy and return behavior.**

- **Question:** Would different stop offers save active minutes without reducing later cold performance or discouraging return?
- **Method:** Randomized-offer ITT using stop-coin assignments. Model-assisted evaluation of nearby stop-offer policies is secondary. Estimating an effect of actual session duration requires the additional instrumental-variable assumptions already stated in `stop_coin.py:39`.
- **Build:** Proposed `stop_policy.py` (~250–450 lines), reusing session, trajectory, price, and stop-coin readers; another ~150 lines for clustered contrasts and missing-return bounds.
- **Minimum useful data:** At `p=0.05` for each forced arm, 100–300 eligible boundaries yield only about **5–15 assignments per arm**, often in fewer sessions. Even optimistic binary-outcome interval half-width is approximately `6.20/√N`: **0.62–0.36**. A 20-point effect at 80% power requires roughly **1,960 eligible boundaries**, before clustering/censoring.
- **Decisive result:** A stable joint result on minutes, return, and cold outcomes, with a strong enough randomized first stage if interpreting duration causally. Fewer minutes alone is insufficient.
- **Product route:** Update the seeded `κ0`/return-model posterior rather than select a fixed session limit. A changed likelihood or stop-offer policy receives a successor tag. The offer’s possible direct effect on motivation must remain explicit.

**4. Diagnostic measurement stopping under competing fitted worlds.**

- **Question:** Would a different diagnostic stop/check rule save effort while preserving subsequent cold performance?
- **Method:** Hybrid. First fit/validate a small categorical observation model against held-out, exactly bound vault outcomes. Then run supported diagnostic policy variants with posterior uncertainty and competing plausible worlds. Use the probe/no-intervention randomizations for a separate empirical comparison where possible.
- **Build:** Proposed `vault_world.py` (~400–700 lines), diagnostic target/cost adapter (~250–400), experiment runner (~150–250). Goal-date evaluation additionally needs action-specific learning, retention, uptake, and return dynamics; adding those is substantially more than a small extension.
- **Minimum useful data:** Observation-model validation may become informative with roughly 100–200 independent matched outcomes if predictive gains are substantial. Estimating distinct response rows for many hypotheses and repair effects needs much more. A vault with 100–300 total attempts is unlikely to support both. Independent causal truth may be rarer still.
- **Decisive result:** Predictive validation passes, estimated gains survive parameter uncertainty and all adequately fitting worlds, and randomized evidence agrees where support exists. Otherwise the finding remains a model-dependent sensitivity result. Thousands of simulated episodes narrow Monte Carlo error, not uncertainty about the learner.
- **Product route:** A learned response-likelihood, repair-effect, or stopping-value parameter with an explicit seeded prior, under an algorithm tag. Do not transplant the old study’s strength/stakes grid or “value per nat” winner.

Standalone lesson-offer comparisons are plausible later, but lower priority than D21: they combine target selection, show/no-show, uptake, lesson content, and sparse delayed outcomes. The necessary joint-target propensities exist; adequate outcome volume is not established.

### 4. Cheapest first experiment: validate the observation model and count identifiable comparisons

**Brief:** build a read-only report called, provisionally, `offline_policy_readiness_v1`. It answers:

> Does the vault-conditioned observation model predict held-out cold answers better than a running marginal baseline, and how much independent, supported evidence exists for the mixture comparison?

This is experiment 1’s first phase. It is deliberately a falsification and feasibility experiment, not a declaration of a better policy.

**Inputs.**

- An existing SQLite **backup-API copy** of the vault, plus the matching local configuration/material needed by read-only outcome/protection readers. Use the audited copier when preparing that copy in a separately authorized execution; copying the main SQLite file alone is unsafe under WAL (`src/learnloop/db/copies.py:1`, `:42`).
- Fixed analysis cutoff, source revision, algorithm/version strata, and declared target/outcome definition.
- `router_decisions`, objective/state traces, assignments, presentations/block events, session receipts, attempts, grades, exposure/help/protection records, `forecast_receipts`, `item_serve_inputs`, and relevant VOI receipts.
- No model/provider credentials, generation jobs, migrations, rebuild, or network capability. Open the supplied copy read-only. The scoping study has not made that copy.

**Concrete implementation.**

1. **Count eligibility before computing effects.** Report decisions by design/version; exact, deterministic, missing and unserved propensities; policy disagreement; closed windows; unique attempts/outcomes; sessions/days; assignment, administration and completion; and every exclusion/censoring reason. Check whether existing derived outcomes are current enough to use.
2. **Validate probabilities from the recorded design.** Recompute mixture distributions from frozen weights/support/failure rules. Account for stop/probe overrides. Verify chosen-action probability, normalization, support membership, and seed/draw agreement where sufficient records exist. Keep topic inclusion, item selection, and redraw probabilities distinct.
3. **Define the first observation-model target narrowly.** Use the already vault-conditioned AD posterior predictive distribution captured **before presentation**, scored on the same presentation’s eligible answer. Primary evaluation subset: administered randomized cold checks with a matching valid forecast. Secondary: other independently classified cold presentations, explicitly conditional on selection.
4. **Use exact captured forecasts, not today’s reconstructed predictions.** Join `forecast_receipts` to `plan_presentations` and the answering attempt; inspect snapshot target, cutoff, event definition, and provenance. `adaptive_difficulty/scoring.py:44` already provides a pure-read, zero-model-call scoring seam. Do not call its rebuild entry point. Its ordinary eligibility policy can exclude repeats; evaluate repeat receipts only under a separately named rule.
5. **Name and freeze the baseline:** the **prequential Jeffreys-smoothed marginal success rate**, `(successes + ½)/(observations + 1)`, using only earlier labels available when each forecast was issued, with the same outcome definition. The half-counts are an explicit reference-prior convention, not product tuning. Compare a past-only last-outcome or matched saved predecessor baseline as sensitivity where available.
6. **Score prospectively.** Each saved prediction is held out from its own eventual answer. Any optional calibration fit uses earlier time blocks only; all forecasts resolving on one outcome stay together. Freeze that procedure before looking at scores. Report paired log-loss difference, Brier difference, calibration totals, and temporal uncertainty. One attempt contributes one primary observation, regardless of how many receipts predict it.
7. **Apply the research validity check.** Continue toward policy search only if the observation model’s held-out log loss is better than the named baseline with a positive lower uncertainty bound on `baseline loss − model loss`. If the interval includes zero, eligible data are absent, or dependence prevents a defensible interval, the experiment stops with “not established.” No Eedi adequacy constants are inherited.
8. **If the check passes, report overlap and achievable precision for the mixture contrast.** Do not immediately run a broad search. An OPE phase still needs outcome-observation assumptions and sufficient supported closed windows. A correct next-answer model has not validated learning effects, returns, or a full rollout world.

This meets the required “world predicts held-out outcomes first” condition at the smallest honest scope: **the world’s observation component**. A validated full vault transition world was **not found**. Passing this check cannot certify one.

**Outputs: counts and statistics only.**

A stdout JSON report and compact summary containing:

- eligibility/censoring counts and independent-unit counts;
- probability-reconstruction discrepancies;
- predictive losses and paired differences with intervals;
- cold-outcome coverage, completion rates and lag summaries;
- supported-action fractions, weight summaries, effective sample sizes;
- closed mixture-window counts and estimated detectable-effect scale;
- a statistical status: adequate prediction, inadequate prediction, or insufficient evidence.

No learner text, item content, raw row exports, fitted policy installation, or product-state writes are needed.

**Size/cost.** Approximately 300–500 lines for the first read adapter/report and 100–200 for temporal scoring and diagnostics, mostly reusing existing readers. This is a small local statistics job, with no new model calls. The current `evsi simulate`/`multisim` commands are not the entry points: they can fit Eedi worlds and write substantial artifacts (`src/learnloop/cli/evsi.py:64`, `:236`).

**Minimum data and possible conclusions.** For paired loss differences with standard deviation `s` and improvement `δ`, the approximate 80%-power requirement is `n≈7.84s²/δ²` independent observations. For illustration, `s=0.25` and `δ=0.05` require about **196**; these are planning values, not observed estimates or a product threshold. With 20–60 randomized checks, only a large predictive failure or gain may be clear. Report the actual interval rather than imposing a convenient “30 rows is enough” rule.

**Threats to validity.**

- Check completion and returning are not randomized; a pooled completion correction is an assumption, not a known observation propensity.
- Grading revisions, held grades, protection, and retrospective canonicalization can change which outcomes resolve.
- Receipt timestamps can be valid without every likelihood input having an exact cutoff.
- The target may change across item revisions, surface groups, goals, and algorithm tags.
- Multiple decisions can share one later answer; adjacent evaluation windows overlap.
- The frozen model may predict selected easy items well while predicting unsupported actions badly.
- A cold-answer predictor is not a learning-effect estimator. Reweighting existing decisions does not validate a new candidate generator or long-run policy.

### 5. What not to do, and what to preserve next

**Do not infer these results from the current data.**

- **“The optimal lifelong policy.”** One-step recommendation effects under the evolving router are a different estimand from deploying a fixed alternative indefinitely. The objective spec already makes that distinction (`docs/specs/spec_router_objective_v1.md:85`).
- **“A higher embedded check count improves learning.”** Topic randomization at a fixed daily count identifies sampling over topics, not an arbitrary change in count. A numeric-rate mode supplies a different design; do not assume the vault used it.
- **“This learner benefits from longer actual sessions.”** Availability and motivation affect duration and return. The stop coin randomizes offers, not minutes.
- **“Lessons work because accepted offers outperform declines.”** Acceptance is selected. Evaluate the offer policy, including declines and nonreturn.
- **“Open picks are more accurate because subsequent probes agree.”** Being probed is downstream selection; the code labels this limitation (`router_objective/picks.py:10`).
- **“The diagnosis was true because repair succeeded or the factor closed.”** The retained live report explicitly rejects that interpretation (`live_report.py:28`).
- **“A seed lets us replay unobserved answers.”** It replays the algorithm’s draw, not the learner’s counterfactual response.
- **“More synthetic learners solve n=1.”** They reduce simulation noise while preserving structural/model bias.
- **“DR fixes missing support or informative nonresponse.”** It does neither automatically.
- **“Every report interval can be reused.”** Simulation learner bootstraps, Eedi adequacy cutoffs, and row-wise dose intervals are not appropriate unchanged for a dependent single-vault series.

**Logging priorities.**

1. **Finish exact prediction provenance where the current snapshot is only a labeled absence.** EPp is recorded as landed (`docs/reviews/refactor-status.md:445`), and the contract is useful: cutoff, typed/revisioned target members, distribution, model/parameter provenance, and explicit non-issue reason (`docs/specs/spec_evidence_packets_v1.md:345`). However, native VOI snapshots currently state that the evidence cutoff is absent and mark the resolver unversioned (`src/learnloop/scheduling/prediction_snapshots.py:265`, `:284`). An exact native VOI cutoff is **not found** there. Capture it at the producer rather than retroactively certifying it.
2. **Preserve decision-time manifests and candidate identity.** Attach EP2 evidence-manifest references to snapshots and the existing objective trace adapter. Preserve support order, excluded alternatives and reasons, item revisions, target membership, fallback path, final served probability, and conditioning stage. A hash alone cannot reconstruct the target.
3. **Record the full assignment-to-outcome chain.** Keep randomized assignment, actual display, administration, uptake, displacement, abandonment, and outcome binding separate. Preserve missing outcomes with reasons and analysis horizon; do not turn a missed check into a failed answer.
4. **Keep exact conditional probabilities through composition.** EPp’s NULL-propensity and redraw fixes are valuable. Retain their version boundaries. Never replace missing propensities with one, multiply marginal probabilities as though they were conditionals, or use the mixture probability after a coin changed what was served.
5. **Preserve action cost and availability.** Record actual active time and its measurement source, session/end/return links, offered availability, and unfinished actions. D21 draw rows explicitly contain no active time (`migrations/214_adaptive_difficulty_serving.sql:112`); per-offer time must come from linked activity records or remain missing.
6. **Separate observation probabilities from treatment probabilities.** Log every eligible measurement opportunity, assignment probability, administered target, and noncompletion reason. Better future check-rate experiments need randomized rate/count assignments and outcomes not observed solely because the same treatment requested a check.
7. **Keep already-computed counterfactual forecasts, with their limits.** The objective trace already stores per-option forecasts; only taken options can resolve (`router_objective/forecast_resolve.py:9`). Reuse those records. Universal per-candidate snapshots, whole posteriors, forecast-only model calls, and reinstating EVSI shadow stages are explicitly deferred by the evidence-packet spec (`:391`).
8. **Version every eventual product change.** Store learned parameters with prior identity, training cutoff, uncertainty, target/event/resolver versions, and algorithm tag. Research uncertainty should limit the claim; it should not introduce a new shadow stage or an arbitrary evidence gate into live serving.

The feasible transformation is a small vault-evaluation layer shared with the router’s existing readers, with the Eedi simulator retained as a separate mechanism benchmark. The first week should establish whether the vault can support that layer’s predictions and estimands before attempting to discover a winning policy.