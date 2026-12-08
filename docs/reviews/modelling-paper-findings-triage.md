# Modelling paper findings: triage with evidence (phase 1)

Owner, 2026-12-08: "handle these all as bug candidates to resolve. this should be a stage." The modelling paper's
verification record (`docs/paper/VERIFY.md`, "Code observations for the owner", with detail in its section A.4 and in
`docs/paper/CLAIMS.md`) lists 22 observations. This note is phase 1 of that stage: each observation re-read in the
code at `origin/main` (head tag `mvp-0.87`), classified, and, where it is a defect or an unrecorded inconsistency,
demonstrated by a strict xfail on the real code path. Nothing is fixed here.

Classes: **DEFECT** (the code computes something its own contract, docstring, spec or sibling path says it should
not), **BY DESIGN** (two definitions on purpose; where that is recorded), **DOC** (the code is right, the words are
wrong), **DEAD** (unused code or config), **NOT A DEFECT**.

The fail-first tests are in `tests/test_modelling_findings_*.py` (shared builders in
`tests/modelling_findings_helpers.py`). Each is `xfail(strict=True)` with a reason naming its observation, and each
was run with `--runxfail` to check it fails on the stated assertion, not on setup; the failing assertion is quoted
below. Every defect and the one unrecorded inconsistency has a row in `refactor-bug-ledger.md` ("Modelling paper
findings", ids `MP-<observation>`), status open. Numbers labelled **illustration** are computed by the code at the inputs named, to give a sense of size; they
are not measurements of any vault.

## Summary

| # | Observation | Class | Fail-first test | Tag needed | Status |
|---|---|---|---|---|---|
| 1 | Lesson weight's drift cap missing on `predicted_success` | DEFECT | `test_modelling_findings_lesson_weight.py` (2) | yes | open (evidence successor) |
| 2 | `Bank.update` reimplements the ADF step, no re-symmetrization | NOT A DEFECT | none | no | no action |
| 3 | Two mean-centred cosine definitions | NOT A DEFECT | none | no | no action |
| 4 | AD's band probability uses an approximate `erfc` | NOT A DEFECT | none | no | no action |
| 5 | `evaluate_selection` does not check series lengths | DOC | none | no | fixed on branch (landing 1) |
| 6 | Generated delayed check's reveal gate is a lexical stand-in | BY DESIGN (recorded) | none (see 16) | no | recorded; see 16 |
| 7 | `Bank.virtual` overwrites duplicate regressors `_regressed` sums | DEFECT | `test_modelling_findings_ad_model.py::test_07_...` | owner question 2 | open (owner question 2) |
| 8 | `confidence_sequence` tunes ρ from the data | DEFECT | `test_modelling_findings_monitoring.py::test_08_...` | no (pre-registration amendment) | fixed on branch (monitoring landing: the fixed ρ-grid mixture, amendment A19) |
| 9 | Coupling asymmetric after per-LO top-3 truncation | DEFECT | `test_modelling_findings_ad_model.py::test_09_...` | owner question 2 | open (owner question 2) |
| 10 | Runaway guard documented as forcing a stop, only logs | DEFECT (copy) + DOC | `test_modelling_findings_router.py::test_10_...` | no | fixed on branch (landing 1) |
| 11 | Stop acceptance counted two ways | DEFECT | `test_modelling_findings_router.py::test_11_...` | yes | open (decision successor) |
| 12 | Exam-readiness calibration overlay never attached | DEFECT | `test_modelling_findings_exam_readiness.py::test_12_...` | no | fixed on branch (landing 1) |
| 13 | Exam readiness: max over capability slices vs the fold | DEFECT | `test_modelling_findings_exam_readiness.py::test_13_...` | no | fixed on branch (landing 1) |
| 14 | `any_of` modality: certification filters, projection does not | DEFECT | `test_modelling_findings_exam_readiness.py::test_14_...` | yes | open (decision successor) |
| 15 | `misconception_posterior` reads held grades | DEFECT | `test_modelling_findings_evidence.py::test_15_...` | yes | open (evidence successor) |
| 16 | `tutor_qa` token list/set and measurability mismatches | DEFECT | `test_modelling_findings_reveal_screen.py` (3) | yes | open (evidence successor) |
| 17 | Adjudicated `shared_certainty_lcb` above the posterior's certainty; "Floor" comment | DEFECT + DOC | `test_modelling_findings_evidence.py::test_17_...` | no (write-time invariant; the review showed no mass moves) | fixed on branch (comment in landing 1; the write-time invariant in landing 2) |
| 18 | Schedule-refusal receipts carry v4 | DEFECT (label) | `test_modelling_findings_evidence.py::test_18_...` | no | fixed on branch (landing 1) |
| 19 | Surprise uses the undrifted prior variance | DEFECT | `test_modelling_findings_evidence.py::test_19_...` | yes | open (evidence successor) |
| 20 | Unseen prefetch sources get no `β_src` uncertainty | DEFECT | `test_modelling_findings_prefetch.py` | yes | open (decision successor) |
| 21 | `diagnosis.hybrid_keep` is dead | DEAD | none | no | moved out of landing 1 (needs a golden move) |
| 22 | Labels and comments (five parts) | DOC; (b) existing ledger row ADM1-1; (d) unrecorded inconsistency | `test_modelling_findings_probe_admission.py` for (d) | (d) owner question 9 | (a), (c), (e) comments fixed on branch (landing 1); (c)'s filter fixed on branch (landing 2); (e)'s dead code open; (d) returns to the owner (Stage 3 left out of landing 2) |

"Tag needed" follows `docs/algorithm-change-playbook.md` (head `mvp-0.87`; no number is taken here).

---

## 1. Lesson weight: the drifted variance is held at `p_max` on two paths, not on the third

**Class: DEFECT.**

**Evidence.** `learner/lesson_weight.py`: `trajectory_success` and `forecast_p_a` compute
`min(P + sigma2_drift·days, p_max)` (the docstring of `trajectory_success`: "held to `p_max` as the model holds
it"), as mastery itself does (`learner/mastery.py: predicted_logit_variance`). `predicted_success(mu, variance, a, b,
drift, days)` adds `drift·days` with no cap, and it is the function behind four live paths: the first-order check
likelihood in `_resolve_check` (when an attempt left no record), `pool_implied_mass`, the check-time pool `p_A` in
`teacher/checks.py: check_mass`, and the generated-check offset `_update_source_offset`. The last one is the clearest
contradiction: it scores the answer against "the mastery model's predicted success on the question as mastery
applied it", from the application's recorded prior, but mastery applied it at the capped `P_pred`. The check-time
and resolution-time `p_A` of one forecast are also computed by the two definitions, so the forecast pool's `λ`
compares `p_B` with a `p_A` that is not the number recorded when the forecast was made.

**Tests.** `test_01_the_offset_likelihood_drifts_as_mastery_drifted` fails with
`assert 0.7616579278239226 == 0.7768446945302134 ± 1.0e-09`;
`test_01_the_pools_p_a_is_the_same_number_at_check_time_and_at_resolution` fails with
`assert 0.7689342398530866 == 0.7768446945302134 ± 1.0e-09`.

**Consequence.** Only when `P + 0.01·days > 4`, so for an LO whose last evidence is long past (the offset path reads
days since the last evidence) or for a long check horizon on an already-wide state. Illustration: μ = 2, P = 1, 400
days since the last evidence, a = 1, b = 0: 0.7617 uncapped against 0.7768 as mastery applied it (−0.015); μ = 2,
P = 3.5 at a 100-day horizon: check-time `p_A` 0.7689 against resolution `p_A` 0.7768. The direction is always the
same: the uncapped variance pulls the predicted success toward 0.5, so `δ_gen` (and, through `pool_implied_mass`,
the applied mass) is learned from a prediction that is slightly too uncertain. In ordinary use the cap rarely binds
(cold-start variance 3.0, horizons of days to weeks); rarely practised LOs and long horizons reach it.

**Fix.** Apply the same `min(·, p_max)` inside `predicted_success` (it takes the mastery config or a `p_max`), so all
five paths share one definition.

**Needs.** Persisted meaning: the applied mass of new checks (recorded on `lesson_checks`), the replayed lesson-weight
state and `δ_gen`. A tag with `Link(tag, whole_vault_rebuild)` (the lesson-weight state is DERIVED and replayed), an
upgrade-table row and a test row. No migration. No identity pin is expected to move (the cap changes values, not
keys); the effective-defaults golden moves only by the tag line.

## 2. `Bank.update` reimplements the ADF step and does not re-symmetrize

**Class: NOT A DEFECT** (with an optional comment).

**Evidence.** `adaptive_difficulty/model.py: Bank.update` is the same moment-matching step as
`adf_numeric.adf_update`, vectorized over the bank's `B` rows, with a per-row mask (`rows`) and the item residual
`(a·τ₀)²` folded into the quadrature (the tilted moments of `η + ε` mapped back to `η` by `ratio = v/v_total`), none of
which `adf_update`'s one-row signature carries. With the residual set to zero the two agree: one step on a one-row
bank differs by at most 1.7e-16 in the mean, 1.1e-16 in the covariance and 3.3e-16 in `log Z` (checked for this note).
The covariance update `S += gain_v·K Kᵀ` is an outer product, exactly symmetric in floating point (`K_i·K_j` and
`K_j·K_i` are the same product), and every other transition (`add_linear`, `_append`, `drift`) writes symmetric
entries; after 200 random updates and drifts on a six-facet bank `max |S − Sᵀ|` was exactly 0.0. `update_joint`,
which inverts matrices, does re-symmetrize.

**Test.** None: nothing computes a wrong value.

**Fix.** Optional: one sentence in `Bank.update`'s docstring saying why it does not call `adf_update` (rows, mask,
residual) and that the outer product keeps `S` symmetric. No persisted meaning.

## 3. Two mean-centred cosine definitions

**Class: NOT A DEFECT.**

**Evidence.** `db/stores/embedding_vectors.py: retrieve` centres the stored vectors as they are;
`source_retrieval/b4.py: _centered_scores` unit-normalizes first. They differ only for vectors that are not unit
length. Every vector the provider path stores is normalized at write time
(`ai/providers/openai_embedding.py`: "MRL truncation preserves direction after normalization", every row divided
by its norm), and `retrieve` re-normalizes when it truncates. B4 is an offline benchmark (`b4.py`'s docstring: vectors
"live in the output directory's cache, never in the vault"). On 50 random unit vectors stored as float16 the two
scores differ by at most 9.2e-6 and rank identically (checked for this note).

**Test.** None. **Fix.** None needed; a sentence in `_centered_scores`'s docstring that it matches `retrieve` on
unit-length inputs would close the question.

## 4. AD's band probability uses an approximate `erfc`

**Class: NOT A DEFECT.**

**Evidence.** `adaptive_difficulty/model.py: _erfc` is the Numerical Recipes Chebyshev fit, documented in its
docstring ("fractional error < 1.2e-7 everywhere"). Measured against `math.erfc` on 200,001 points in [−8, 8], the
largest absolute error of `normal_cdf` is 4.2e-8, so `band_probability` (a difference of two CDF values) is within
8.3e-8. The node counts of the same module are declared numerical resolution (spec §18.4), and this is the same kind
of choice.

**Test.** None. **Fix.** None.

## 5. `robust_composition.evaluate_selection` does not check series lengths

**Class: DOC.**

**Evidence.** The `zip` of the winner's and runner-up's per-member series carries
`# noqa: B905  the two ensembles' series lengths aren't checked here`. They are checked: twenty lines earlier the
function raises `EnsembleShapeError` when the candidates' ensembles differ in size (`sizes = {len(ens.members) ...}`),
`_distinct_ranked` drops whole candidates and never members, and `_ensemble_eig_per_second` returns one value per
member. The comment predates or ignores that guard; it is the eighth of the `refactor-a5.md` B905 owner list.

**Test.** None (no value is wrong). **Fix.** `zip(..., strict=True)` and drop the `noqa`; strike the entry from
`refactor-a5.md`'s owner list. No persisted meaning.

## 6. The generated delayed check's reveal gate is a lexical stand-in

**Class: BY DESIGN, recorded.**

**Evidence.** `teacher/delayed_generated.py`, module docstring item 3 and `screen`'s docstring: the Decider's shared
reveal judgment "is not built yet, so its lexical stand-in decides", the judge is stamped on every receipt as
`REVEAL_JUDGE = "lexical_stand_in:span_answer_overlap"`, and where the stand-in cannot establish independence the
verdict is `uncertain`, never `passed`. The replacement is queued (reveal adjudication by the Decider, owner
2026-11-18). The design is recorded; the stand-in's own defects are observation 16.

**Test.** None here; observation 16's screen tests exercise it. **Fix.** The queued reveal-adjudication work.

## 7. `Bank.virtual` overwrites duplicate regressor indices that `Bank._regressed` sums

**Class: DEFECT.**

**Evidence.** `adaptive_difficulty/relatedness.py: VaultStructure._regression` appends one regressor per partner LO
per present facet, so two partner LOs that share a facet list it twice (`('F:g', 'F:g')`). `Bank._regressed`
contracts through `einsum`, which sums the duplicates (coefficient `c₁ + c₂`); `Bank.virtual` writes
`coef_full[:, idx] = ...`, so the last write wins (coefficient `c₂`). `View.projection` (`state.py`) uses
`virtual` for every facet or cell coordinate not yet created, so the subject view's prediction for an item whose
facet is new disagrees with the coordinate created when that item is answered. `virtual`'s docstring promises the
coordinate "as it would be created now".

**Test.** `test_07_a_virtual_coordinate_predicts_what_the_created_one_holds` fails with
`assert (np.float64(0...307560631086)) == approx((0.609...77 ± 1.0e-09))`.

**Consequence.** Illustration (three unassisted successes on the shared facet, the grid row with the largest
coupling): virtual mean 0.203 and variance 0.686 against the created coordinate's 0.610 and 0.970. The virtual
prediction is pulled toward the prior and is too confident, so AD's `p̄` and `P_band` for items on new facets are
wrong in the selection draw (logged propensities stay exact for the wrong distribution). **Reached only with
`adaptive_difficulty.learned_coupling` on** (default off, on only after the owner adopts a coupling version,
owner decision 2026-10-19) and only when two coupled LOs share a facet.

**Fix.** `np.add.at(coef_full, (slice(None), idx), scale[:, None] * raw[None, :])`, or deduplicate the regression
(summing raws) in `_regression` so both paths read one list.

**Needs.** Changes AD's subject-view predictions and selection when coupling is on; AD is never evidence (no
mastery, no certification). A tag if any vault can have `learned_coupling` on before it lands (owner question 2);
if none can, it can land as an AD correction under the coupling switch without a tag. No migration, no pin.

## 8. `monitoring.confidence_sequence` tunes ρ from the data

**Class: DEFECT** (the contract is anytime validity: "Watching it continuously is honest").

**Evidence.** `adaptive_difficulty/monitoring.py: confidence_sequence` sets
`rho = n0 · mean(half_ranges²) / (L + log(1 + L))` over the increments seen so far. The two-sided normal-mixture
boundary `|S_n| ≤ sqrt(2(V_n + ρ) log(sqrt((V_n + ρ)/ρ)/α))` is a time-uniform bound (miss probability at most α
over all n at once) for a ρ fixed before the data. With ranges given (every live call passes them), ρ moves with n
whenever the predictable ranges drift. Amendment A7 (`docs/reviews/adaptive-difficulty-ad23.md`) records the
predictable-range variance process and "ρ tuned at n0 = 200 increments of the mean range"; it does not say the mean
is the running realized one, and the guarantee it claims ("anytime-valid") is the fixed-ρ one. With constant ranges
`rho_n` is constant and nothing is lost; the existing null test (`test_ad3_monitoring.py`) draws i.i.d. ranges and
checks every 25 steps, which is why it passes.

**Which guarantee is lost, and by how much.** The time-uniform coverage `P(∃n: |S_n − nμ| > B_n) ≤ α`. The
simulation in the test file (seeded, deterministic; increments Rademacher × half-range, the extreme sub-Gaussian
case; mean exactly 0; checked at every n; 20,000 runs of 2,000 increments, the first 500 at half-range 0.01, then
half-range 1, the shape of early near-certain forecasts followed by contested ones) misses in **5.875%** of runs
with the code's ρ, against **3.165%** with the same rule tuned once on the design's mean range. Other shapes measured
for this note (20,000 runs each): constant ranges 3.3% for both; 100 quiet then 900 contested 4.7% (2.9% fixed);
300/700 5.5% (3.1%); 1,000/2,000 6.2% (3.6%). So the miss rate roughly doubles and exceeds α = 5% by about a fifth
under range drift; a reversed drift (contested first, then quiet) makes it more conservative.
`test_08_the_vectorized_boundary_is_the_codes_boundary` (passing) checks the simulation's boundary equals
`confidence_sequence`'s half-width × n.

**Test.** `test_08_the_sequence_covers_a_zero_mean_at_every_time_in_at_least_95_percent_of_null_runs` fails with
`AssertionError: (0.05875, 0.03165) / assert 0.05875 <= 0.05`.

**Report lines that depend on it.** `report.py: _flags_and_lines` (the auto-flags `sharing_worse_than_topic_only`,
`coupling_worse_than_uniform`, `reading_worse_than_no_reading`, `verdicts_worse_than_no_verdicts`,
`lessons_worse_than_no_lessons` and their honest lines "helping / hurting / can't tell yet", each recommending a
switch to the owner), `report.py: _field_rule` (the `sequence` beside each field-rule bootstrap), `dose_report.py`
(the "tested by randomized offers" label's IPW sequence) and `scoring.py: _paired` (the forecast audit's paired
log-loss intervals). The simulation gates in `sim/ad_gates.py` and `sim/ad_synthetic.py` use the same function. All
are monitors: nothing is gated or stored, but a "hurting" flag that recommends turning a switch off fires falsely
somewhat more often than its stated 5% when forecasts' confidence changes over time.

**Fix.** Keep ρ data-free: either one ρ per comparison from an a-priori range (pre-registered), or, better, a
discrete mixture of the normal-mixture supermartingales over a fixed ρ grid (a mixture of supermartingales is one,
so the bound stays time-uniform while adapting to the scale). Either is a new pre-registration amendment.

**Needs.** No persisted meaning (reports recompute on demand); no tag. It changes reported verdicts, so it needs the
owner's amendment to the AD23 pre-registration (owner question 6) and the gate figures re-run under it.

## 9. Coupling is asymmetric after per-LO top-3 truncation

**Class: DEFECT.**

**Evidence.** `relatedness.py: VaultStructure.coupling` symmetrizes (`C_LM` is the mean of the two sides, the spec's
§5.10 pair rule: "A pair is coupled when either side names it") and then keeps each LO's top three independently
(the comment: "symmetrizing can give an LO more partners than it named"). So `M ∈ coupling(L)` does not imply
`L ∈ coupling(M)`. A facet coordinate is regressed on its LO's partners when it is created (`_partners` reads
`coupling(lo)` of the facet's own LOs), so the a-priori correlation between two facets depends on which was created
first. Neither the spec nor the code records that order dependence.

**Test.** `test_09_the_prior_correlation_of_two_coupled_facets_does_not_depend_on_creation_order` fails in
`np.testing.assert_allclose` (Not equal to tolerance) after the passing check
`"M4" not in coupling("L") and "L" in coupling("M4")`.

**Consequence.** Illustration: L named by four LOs (three strong, one moderate): at the most-coupled grid row,
`corr₀(F:f, F:g4)` is 0.375 when `f` is created first and 0.0 when `g4` is. AD's sharing then depends on the order
the learner met the topics. Reached only with `learned_coupling` on and an LO with more than three partners after
symmetrizing (an LO many others name).

**Fix.** Truncate pairs, not per LO: keep a pair when it is in both sides' top three (or in either's), so the kept
set is symmetric; record the rule in §5.10. *(Corrected 2026-12-08 after the plan review: "either's" would break the
three-partner cap; the fix is a greedy symmetric b-matching, pairs by strength then id, kept while both ends have fewer
than `MAX_COUPLED`. Lazy regression also stays order dependent for a facet with several coupled partners (measured
0.75 against 0.53), so this removes only the asymmetry's share; §5.10 records it. If coupling is on anywhere, the tag
is the evidence successor's rebuild: AD's tables are DERIVED.)*

**Needs.** As 7 (owner question 2). No migration, no pin.

## 10. The runaway guard is documented as forcing a stop offer but only logs

**Class: DEFECT (one learner-visible line) + DOC.**

**Evidence.** `router_objective/price.py`'s module docstring and spec `spec_router_objective_v1.md` §8.6 say that past
`session_guard_minutes` (default `3·m̄`) "a stop offer is forced into the support". The built behaviour: only
`router_objective/trace_assembly.py: block_trace` calls `guard_minutes`, to record `guard_crossed` on the trace. The
stop is in every non-contest reversible support anyway (`daily_plan/objective_chooser.py`:
`support_order(..., stop_offered=True)`; RO4 §8.2's soft-budget frame, "stop at every reversible boundary",
`docs/reviews/router-ro4.md`), so the guard's forcing is already met there. Where it is not met is an IH2 contest
(follow-ups against a lesson offer): the support is the contest alone (the engine: "a stop can't take a follow-up's
place"), yet `router_objective/trace.py: explain` adds "This session ran long, so stopping was offered among the
options; you can keep going." whenever `guard_crossed` is set, without reading `stop_in_support`.

**Intended behaviour.** The documented forcing predates RO4's frame; RO4's always-offered stop subsumes it, and IH2's
rule deliberately keeps stop out of a contest. So the built behaviour is the intended one except for the explanation
line; the docs are stale. The one open point is whether a guard crossing should override IH2's rule (owner
question 3; recommendation: no).

**Test.** `test_10_the_guard_line_claims_a_stop_offer_only_when_the_support_held_one` fails with
`assert not ['This session ran long, so stopping was offered among the options; you can keep going.']`.

**Consequence.** A false sentence in the glass-box "how was this chosen" text, only after a session of three times
the remembered minutes that reaches an IH2 contest: rare. Nothing else reads `guard_minutes`.

**Fix.** Condition the line on `stop_in_support`; reword `price.py`'s docstring (the guard is recorded and reported;
the soft-budget frame already offers stop at every reversible boundary outside contests); the spec's §8.6 sentence is
the owner's to amend.

**Needs.** Nothing persisted (the trace row is unchanged; `explain` renders at read time). No tag.

## 11. Stop acceptance is counted two ways

**Class: DEFECT.**

**Evidence.** `daily_plan/objective_inputs.py: _stop_accept` (the stop-acceptance Beta, §4 row 7, an input of the
router objective's rollouts) counts raw `session_receipts` rows: an acceptance only from a `kind = 'end'` row, every
`offered_stop_overridden` row whatever its kind, no per-decision deduplication. `router_objective/stop_coin.py:
_decision_stop_responses` (the κ₀ likelihood) keeps one response per `stop_decision_id`, the last `stop_response`
winning, and reads a `stop_response` with `offered_stop_accepted` as an acceptance (mobile v2 landing ruling R2:
*Done for today* on a pending stop, `sessions.record_stop_acceptance`). `stop_response` rows have no uniqueness
(`migrations/243`: the unique index covers only `availability` and `end`), so *Keep going* twice on one standing stop
writes two overrides (`engine._keep_going_past_pending_stop`). `_stop_accept` was not updated for R2.

**Test.** `test_11_the_stop_acceptance_beta_counts_what_the_kappa_likelihood_counts` fails with
`{'overridden': 2} != {'overridden': 1}` and `{'accepted': 0} != {'accepted': 1}` for one stop a device took
(the session then closed with `app_closed`) and one stop overridden twice.

**Consequence.** Illustration: the default prior Beta(1, 1) becomes Beta(1, 3) (mean 0.25) where the per-decision
count gives Beta(2, 2) (mean 0.5). The rollouts value the stop branch with a lower acceptance probability than the
learner shows, biased toward override whenever a stop is overridden more than once or a device acceptance ends in
anything but an accepted end. Reached on every vault with RO0 receipts; the size grows with phone use and repeated
*Keep going*. (A plan-complete end with no stop decision counts in `_stop_accept` and not in `stop_coin`: a
difference in scope that the fix should decide explicitly.)

**Fix.** One reader: `_stop_accept` counts `_decision_stop_responses(connection)` (per decision, R2-aware), with a
`created_at <= now` bound for replayed decisions, plus an explicit rule for plan-complete ends.

**Needs.** It changes the router objective's input and hence live router decisions (logged propensities); RO changes
have each carried a tag. A tag with `Link(tag, idempotent_projection)` (only new decisions change). No migration.

## 12. The exam-readiness calibration overlay is never attached

**Class: DEFECT.**

**Evidence.** `goals/exam_readiness.py: exam_readiness_report` attaches the overlay when
`items.get("count", 0) > 0`; `goals/exam_calibration.py: _reliability_table` returns the size as `"n"` (only its
bins carry `"count"`). So `has_calibration` is always false and `row.calibration` is never set, end to end: the
overlay is read in `cli/app.py` (the `if report.has_calibration:` block) and the sidecar's
`handlers/ingest.py` exam-readiness handler, and neither has ever shown it. The `except Exception: # pragma: no
cover` around it would also hide any error.

**Test.** `test_12_the_calibration_overlay_attaches_when_exam_predictions_were_scored` (a blueprint vault with four
scored exam predictions; `calibration_report` reads n = 4, Brier 0.025) fails with
`assert report.has_calibration` / `where False = ExamReadinessReport(... has_calibration=False ...)`.

**Consequence.** The learner never sees "how well past predictions held up" beside the predicted score, which the
module docstring (ING M8) promises. Reached every time the report runs on a vault with practice-exam data. Note for
the fix: the overlay is the whole vault's item Brier attached identically to every family row, not a per-family
calibration; label it so.

**Fix.** Read `items["n"]` (and narrow the bare `except`).

**Needs.** Report only; nothing persisted. No tag. The sidecar serializer snapshot may need its `calibration` field
shown when present.

## 13. Exam readiness takes a maximum over capability slices where the shared reader folds them

**Class: DEFECT.**

**Evidence.** `exam_readiness.py` reads `repository.canonical_facet_recall_states()` directly and keeps, per alias-
resolved facet, the largest `recall_mean` over its capability rows; its `component_recall` ignores the capability.
`learner/facet_state_reader.py` is the one adapter consumers are to use ("each read site calls one wrapper instead
of a hand-rolled canonical query"): `_fold` adds Beta pseudo-counts across capabilities and resolves facet merges
(`facet_merge_map`), which `canonical_facet_id` (aliases only) does not. The goal screen's blueprint readiness
(`goal_projection.project_lo_blueprint_readiness`) reads the fold and the mastery-blended `predicted_facet_recall`.

**Test.** `test_13_exam_readiness_and_the_goal_projection_read_one_facet_belief` fails with
`assert 0.855 == 0.5277777777777778 ± 1.0e-09`.

**Consequence.** Illustration: a facet strong at one capability (0.9) and weak at the one the blueprint names (0.2):
exam readiness shows Ready 0.855, the goal screen 0.528 for the same blueprint (slip 0.05). Max is optimistic, so the
exam table overstates readiness whenever a facet has been observed at several capabilities, which is ordinary for
LOs with blueprints; a merged facet's evidence is also split across its old ids.

**Fix.** Build exam readiness's `component_recall` from `CanonicalFacetStateReader` and the same
`predicted_facet_recall` blend as the goal projection (or call `project_lo_blueprint_readiness`), so the two screens
show one number.

**Needs.** Report only (exam readiness is not stored). No tag.

## 14. `goal_certification` and `blueprint_projection` treat `any_of` modality differently

**Class: DEFECT** (in the projection).

**Evidence.** Knowledge-model §8.2 (`vault/models.py`'s `RequirementModality` comment): "only `hard` and exercised
`path_specific` requirements materially affect task likelihood/attribution". `blueprint_projection.project_recipe`
applies that filter (`GATING_MODALITIES`) to `all_of` and `integration` but takes `max` over every `any_of`
alternative whatever its modality. `goal_certification.recipe_gaps` filters `any_of` by `CONTRACT_MODALITIES` (the
same set) and its docstring claims "the semantics `project_recipe` already projects with". The synthesis contract
(`content/synthesis/ai_contracts.py`) lets the model emit any modality on an `any_of` component, so the case is
reachable from generated blueprints.

**Test.** `test_14_a_facilitating_alternative_moves_the_projection_no_more_than_a_facilitating_conjunct` passes its
`all_of` control and fails on the `any_of` side with `assert 0.9025 == 0.19 ± 1.9e-07`.

**Consequence.** Illustration: recall 0.2 on the hard alternative and 0.95 on a facilitating one projects 0.9025;
the hard alternative alone projects 0.19, and certification counts only the hard one. An `any_of` group of only
facilitating alternatives is the reverse: it lowers the projection by its max while certification ignores the group.
The projection feeds the goal screen's readiness and `scheduling/selection_rewards.predict_item_success` (item
predicted correctness in selection). Reached only for blueprints with a non-contract `any_of` component.

**Fix.** Filter `recipe.any_of` by `GATING_MODALITIES` in `project_recipe` (an empty filtered group contributes no
factor), matching certification.

**Needs.** It changes scheduling selection's predicted correctness: a tag, `Link(tag, idempotent_projection)` (the
projection is computed live, not stored). No migration.

## 15. `misconception_posterior` does not skip held grades

**Class: DEFECT.**

**Evidence.** `diagnosis/misconceptions.py: misconception_posterior` multiplies the odds by `(1 − sens)/spec` for every
attempt on a discriminating item with no fire. A held grade writes no error event at all
(`attempts/attempts.py`: "A held grade asserts no learner error ... write no error event"), so every held attempt on
a discriminating item reads as a clean answer. `held_grades.py`: a held grade "is no evidence anywhere: no outcome
... no observation"; probe evidence (`diagnosis/probe_evidence.py`) and the exam calibration filter it, and the
verification pass found error-event auto-resolution does too.
`update_misconception_posteriors_and_resolve` runs after every attempt and in replay, and resolves below
`tau_misconception_resolved` (0.15).

**Test.** `test_15_a_held_grade_leaves_a_misconceptions_posterior_where_it_was` (a held grade through the shared
attempt step, confirmed held by the ledger predicate) fails with `assert 0.19718309859154926 == 0.7 ± 1.0e-12`.

**Consequence.** Illustration (sensitivity 0.9, specificity 0.95): a severity-0.7 belief falls to 0.197 after one held
grade and to 0.025 after two, below 0.15, so the registry row is resolved (and its source events with it) on grades
nothing validated, possibly grades held precisely because the grader saw something it could not locate. Reached when
an LO with a registry misconception and a discrimination row gets a held grade on that item.

**Fix.** Skip attempts in `held_attempt_ids(repository, ...)` in the loop (LR 1, as an unlinked item), as the other
readers do.

**Needs.** The registry's status is re-derived in replay (`substrate/replay.py`), so a tag with
`Link(tag, whole_vault_rebuild)`; the shadow rebuild reports rows whose status flips back to active. No migration.

## 16. Token list/set and measurability mismatches in `tutor_qa.py`

**Class: DEFECT** (two related ones).

**Evidence.** `tutor/tutor_qa.py`. (a) `span_answer_overlap` decides whether a key is "short" by its content tokens
as a **list** (`len(content) >= _LEAK_MIN_TOKENS` defers to `answer_leak_overlap`), and `answer_leak_overlap` counts
them as a **set** and returns 0 below three distinct tokens. A key such as `True False False` (three listed, two
distinct) falls between the two: neither the token-sequence match nor the overlap measures it. (b)
`span_answer_measurable` returns False for a one-token key without a digit, its docstring saying such keys are left
"to `answer_leak_overlap`"; but `answer_leak_overlap` does measure a key of 12 or more characters (the normalized
substring case), so e.g. `diagonalizable` is measurable and is called unmeasurable. Both feed the generated delayed
check's screen (`teacher/delayed_generated.screen`, observation 6) and (a) also the tutor's span withholding and the
reveal debits.

**Tests.** `test_16_a_span_that_states_a_short_repeated_token_key_leaks_it` fails with
`assert False / where False = span_leaks_expected('Checking the three claims: true, false, false.', 'True False False')`;
`test_16_the_screen_refuses_a_check_whose_short_key_the_lesson_displayed` fails with the screen's verdict `passed`
(`independence: key_measurable True`); `test_16_a_long_one_word_key_the_lesson_never_showed_passes_the_screen`
passes its control (a lesson that shows `diagonalizable` is refused as `answer_shown`) and fails with
`('screen_uncertain', {'key_measurable': False, ...}) / assert 'uncertain' == 'passed'`.

**Consequence.** (a) is under-strict: a generated check whose short multi-part key the lesson displayed verbatim
passes the screen and its answer is served as a cold measurement; a retrieved span that states such a key is not
withheld from the tutor. (b) is over-strict: every generated check whose answer is one long word is withdrawn
(`missing`, gate `screen_uncertain`) even when the lesson never mentioned it. Reached for those answer shapes, which
are ordinary in generated checks (multi-part true/false; single technical terms).

**Fix.** Count distinct content tokens in `span_answer_overlap`'s "short" test (and in `span_answer_measurable`), and
make `span_answer_measurable` true for a one-token key of 12+ characters; bump `SCREEN_VERSION`.

**Needs.** It changes which generated checks pass the screen, which spans the tutor sees and the reveal accounting,
hence which answers count as cold (the 2026-10-17 rule: a change to which items are served as measurements is a
successor): a tag with `Link(tag, idempotent_projection)` and a new `SCREEN_VERSION`. Screens already recorded keep
their receipts. No migration.

## 17. Adjudicated `shared_certainty_lcb` can exceed the posterior's certainty; the "Floor" comment

**Class: DEFECT** (bounded-trust adjudications) **+ DOC** (the comment).

**Evidence.** `attempts/grade_resolution.py: append_adjudication` stores
`certainty_value = trust·c(posterior) + (1 − trust)·c(base)` (1.0 at full trust) as the interpretation's
`shared_certainty_lcb`. `attempts/effective_observation.py`: `epistemic_factor = min(1, certainty_lcb / certainty)`
with `certainty = c(posterior)`. A lower credible bound above its point value contradicts
`robust_composition.certainty_lcb`'s own contract ("the LCB never exceeds the certainty of the un-drawn posterior
mean"). For a full-trust anchor (certainty 1, a point or near-point posterior) the clip to 1 is the intended
"deterministic authority". For a bounded-trust learner clarification it inverts the intent ("so a bounded-trust
clarification reflects its incomplete authority"): a clarification that agrees with the grade sharpens the posterior,
so `certainty_value < c(posterior)` and the mass is discounted; one that disagrees spreads it, so
`certainty_value > c(posterior)` and the mass is not discounted at all. Separately, `certainty_lcb`'s comment
"Floor by the mean-member certainty" sits above `min(point, quantile)`, a cap.

**Test.** `test_17_an_adjudicated_lower_bound_never_exceeds_its_posteriors_certainty` fails with
`AssertionError: (0.4949507556081092, 0.2941227088678231, 0.6957788023483953)`
(stored LCB, posterior certainty, the grade's own certainty before the clarification).

**Consequence.** Illustration: on a graded answer with certainty 0.696, a learner clarification for its least likely
class stores LCB 0.495 against a posterior certainty of 0.294; the epistemic factor is 1.0 where the bounded trust
meant less. Certification mass (Demonstrated credit) from disagreeing clarifications is overstated relative to
agreeing ones. Reached on every learner-clarification adjudication that moves away from the grade's leading class.
*(Corrected 2026-12-08 after the plan review: wrong. Certification mass is `m·min(c, c_LCB)` because the epistemic
factor clips at 1, so the disagreeing clarification banks `m·c(post)` = 0.294·m, below the agreeing one's 0.760·m, and a
cap at `c` changes no computed quantity. What remains is a stored LCB that breaks its own contract.)*

**Fix.** Owner question 5 decides the intended discount; the minimal fix keeps the LCB a lower bound
(`min(certainty_value, c(posterior))` on write, and the same `min` at read time for stored rows), and rewords the
comment to "Cap".

**Needs.** Certification mass is derived on replay from stored interpretations, so a read-time cap is a projection
change: a tag with `Link(tag, whole_vault_rebuild)`. Interpretation rows stay immutable. No migration. *(Corrected
2026-12-08: the cap moves no mass, so no tag and no rebuild: a write-time invariant for new rows, with C6's
`certainty_discount`, in the untagged follow-up landing.)*

## 18. Schedule-refusal coldness receipts carry v4 at `mvp-0.85` and later

**Class: DEFECT (label only).**

**Evidence.** `attempts/coldness_receipt.py: record_schedule_refusal_receipt` passes
`receipt_version=COLDNESS_RECEIPT_VERSION` (`coldness_receipt_v4`); every other writer uses `receipt_version(vault)`,
`coldness_receipt_v5` from the own-disclosure tag ("The version a receipt written now for `vault` carries"). The
refusal writer takes no vault. v5's difference is how the reveal scan treats the cold answer's own key display; a
refusal has no administration and no scan, so no dimension differs. No code reads `receipt_version` back (searched:
only the writers name the constants), and the receipt id hashes the opportunity, stage, decision and reason, not the
version.

**Test.** `test_18_a_schedule_refusal_receipt_carries_the_version_its_vault_writes` fails with
`AssertionError: assert 'coldness_receipt_v4' == 'coldness_receipt_v5'`.

**Consequence.** An auditor reading receipts by version sees refusals written today labelled as the older scan
version. No computed value is wrong. Reached on every schedule refusal (repair and certification lanes).

**Fix.** Pass the vault (the six callers in `diagnosis/remediation.py` and `goals/certification_cold_probe.py` have
it) and write `receipt_version(vault)`.

**Needs.** Nothing: receipts already written stay as written; no reader branches on the label. No tag.

## 19. Surprise uses the undrifted prior variance

**Class: DEFECT.**

**Evidence.** `attempts/surprise.py: compute_surprise` computes the Bayesian surprise as
`KL(N(μ_post, P_post) || N(μ_prior, P_prior))` with `P_prior = prior.logit_variance`, the stored variance before
drift, while the posterior came from the update that started at `P_pred = min(P + σ²_drift·Δt, p_max)`; the function's
own docstring calls it "the mastery update's KL". With IRT off (`mastery.irt.enabled = false`) the predictive
variance is also undrifted, unlike `_legacy_update_mastery`. The Bayesian surprise is the `negative_surprise` trigger
of the follow-up gate (`diagnosis/followups.py`: `bayesian_surprise > tau_followup_nats`, default 0.05), a signal of
its score mode, and the learner's logged distribution from which `resolve_followup_thresholds` learns the thresholds.

**Test.** `test_19_the_bayesian_surprise_is_the_mastery_updates_kl` fails with
`assert 1.281735050453707 == 0.3443121104976362 ± 1.0e-09`.

**Consequence.** Illustration (μ 1.5, P 0.5, a full miss, a = 1, b = 0): 0 days since the last evidence 0.146 both
ways; 30 days 0.378 against 0.217; 100 days 1.282 against 0.344. The drift's own growth of the variance is counted as
surprise, so after a gap every answer looks more surprising than the update found it: follow-ups after a gap fire
more readily in score mode, and the learned thresholds drift upward with the learner's gaps. Reached on every graded
attempt with time since the last evidence (IRT-off part: only with IRT disabled, not the default).

**Fix.** Use `predicted_logit_variance(prior, observation, config.mastery)` as the KL's prior variance and in the
IRT-off predictive variance.

**Needs.** Surprise rows and follow-up decisions for new attempts change, and replay recomputes surprise: a tag with
`Link(tag, whole_vault_rebuild)`: `attempt_surprise` is DERIVED and replay recomputes it, restoring each row's
follow-up gate record, so past follow-ups stay as queued (owner question 7). No migration.

## 20. Unseen prefetch sources contribute no `β_src` uncertainty

**Class: DEFECT.**

**Evidence.** `figures/prefetch_model.py` states `beta_src[s] ~ N(0, sigma²)` for every source, σ on the pooling grid.
`OpenPosterior.features` adds a source's coordinate only for sources present in the filtered history (`if source in
self.sources`), so a Thompson draw for a source never built for before treats its offset as exactly 0. The lesson
weight's analogous unseen-LO case adds its prior variance (`WeightState._ensure_lo`).

**Test.** `test_20_an_unseen_sources_offset_is_drawn_from_its_prior` fails with
`assert np.float64(1.913971629279672) == 3.2956196534278424 ± 1.0e-09`.

**Consequence.** Illustration: after two decisions from source `a`, an unseen source's opening logit has predictive
variance 1.914 where its prior says 3.296 (E[σ²] = 1.382 missing). Thompson sampling explores new sources less than
the stated model, and the logged propensities are exact for the narrower distribution. Reached on the first
decisions for every new source. Figures are help, never certification; the cost is a few prebuilds more or fewer.

**Fix.** Carry an extra coordinate for an unseen source at decision time (or add `σ²` of the drawn grid point to the
logit draw for a source outside `self.sources`); bump `MODEL_VERSION` (`prefetch_decision_v3`).

**Needs.** It changes served prefetch decisions; the model's previous change (v2) was gated by a tag
(`FIGURE_WAIT_VERSIONS`), so by that precedent a tag with `Link(tag, idempotent_projection)` and the new model
version. Posteriors are never stored. No migration.

## 21. `diagnosis.hybrid_keep` is dead configuration

**Class: DEAD.**

**Evidence.** `config/schema.py` declares `hybrid_keep` ("Hybrid kNN: shortlist size, fused top-N"),
`diagnosis/split/live.py` passes it into `DiagnosisSettings`, and `diagnosis/split/context.py` keeps
`keep=max(limit, 0)` with `limit = settings.history_error_limit`; nothing reads `hybrid_keep`. Inert under the default
`history_mode = "full"`, and both default to 6, so the hybrid mode's behaviour equals the documented one at defaults.

**Test.** None (no reachable value differs at defaults; a test would need a hybrid-mode diagnosis with a retriever to
show that setting the field does nothing).

**Fix.** Either read `settings.hybrid_keep` for the fused list or retire the field (`config/retired.py`'s
`RETIRED_FIELDS`). Check `tests/test_identity_pins.py` before removing it from `DiagnosisSettings` if the settings are
dumped into a context or receipt hash.

**Needs.** No persisted meaning at defaults. No tag.

## 22. Labels and comments (A.4 items 20 to 23 and 25)

**(a) EVSI exclusion reason. Class: DOC (label).** `scheduling/evsi.py: rank_feasible` labels every non-
`support_weighted` prior basis `uniform_fallback_prior`, including `model_verbalized_prior`; the basis itself is in
`detail`. Nothing branches on the reason. Fix: name the reason for the rule (`prior_basis_not_live`). No tag.

**(b) AD `primed_unbound` for a missing correctness. Class: existing ledger row ADM1-1** (open, ADM2a, due at ADM's
close): `adaptive_difficulty/outcomes.eligibility` reports `primed_unbound` for an unprimed attempt excluded because
its correctness is missing. No new row.

**(c) The history report's split comment. Class: DOC, intent to confirm.** `adaptive_difficulty/scoring.history_report`
says the per-version slopes use "p_now on the first-attempt split"; the loop reads every scored row. Report only.
Recommendation: make the code follow the comment (every other table in that report is keyed by split); owner
question 8.

**(d) The family admission gate on authored rows. Class: INCONSISTENCY, unrecorded.**
`diagnosis/probe_families.run_family_admission_gate` measures pairwise total variation on `instrument.rows`; every
live use (EIG, selection, updates) reads `instrument_conditionals`, the rows composed with the grader channel, whose
separations are about 12% smaller for the default card.
`test_22d_an_admitted_family_separates_its_hypotheses_as_the_live_updates_see_them` (the default card with one word
moved) fails with `assert 0.23099999999999998 >= 0.25` after the passing checks that the authored separation (0.262)
passes and the gate admits. Consequence: a family the gate admits as separating its hypotheses may not separate them
as the probes see them; its low EIG usually keeps it from being picked, so the cost is an admitted but weak family.
Fix if wanted: run the separation stage on `instrument_conditionals(instrument)`. Owner question 9 (it changes which
families are admitted, so which probes are served: a tag if changed).

**(e) Grouped docstring drift. Class: DOC / DEAD.** `params/fitted_params.resolve_grader_channel_prior`'s docstring
says `[0.5, 0.999]`, `_validated_float` checks `(0.5, 0.999]`; the `EVIDENCE_READING_FIX_VERSIONS` comment omits K5-8;
`config/schema.py`'s comment "Kill switch of `HELP_FOLD_ATTACH_ALGORITHM_VERSION`" is orphaned (no field follows); the
stale pre-floor tag-gate docstrings the pass listed; `a = 1` hard-coded in `adaptive_difficulty/state.py`'s simulation
helpers; `AttemptEvent.in_passage_kind` (`adaptive_difficulty/replay.py`) is never set, so the reading transition
argument it feeds is always None (DEAD); `router_objective/price.py: choice_log_likelihood` and `grid_posterior` are
exported and unused (the κ posterior now lives in `stop_coin`; DEAD). None changes a computed value. No tag.

---

## From the outside assessment (D1 to D6)

`docs/reviews/modelling-assessment-adjudication-2026-12-08.md` ("New defects for the bug-candidate stage") confirmed
six defects outside the 22. Each was re-read in the code, classified and given a strict xfail on the real path, as in
phase 1 (ledger rows MP-23 to MP-28, open). Its NEW-3 (lesson gain `= γ × mass` in the rollouts) is RO4's labelled
placeholder, a design question rather than a defect, and is left to the owner as the adjudication says.

| # | Where | Class | Fail-first test | Tag needed | Status |
|---|---|---|---|---|---|
| D1 (MP-23) | `adaptive_difficulty/dose_report.offer_effect` | DEFECT | `test_ad3_dose_arm.py::test_no_line_is_labelled_tested_by_randomized_offers` | no (pre-registration amendment, with 8) | closed on branch (monitoring landing: the "tested" label retired, amendment A19) |
| D2 (MP-24) | `router_objective/weight.posterior` (spec §8.7) | DEFECT in the spec (the code follows it) | `test_modelling_findings_router.py::test_d2_with_no_effect_two_bins_rarely_push_w_to_a_bound` | yes (+ spec amendment) | open (decision successor: CR1 floored by the i.i.d. variance, spec amendment) |
| D3 (MP-25) | `scheduling/review_log.review_log_from_attempts` | DEFECT | `test_modelling_findings_review_log.py::test_d3_the_review_log_applies_no_review_where_the_live_schedule_applied_none` | yes | open |
| D4 (MP-26) | `scheduling/intent/recall_targets.anchors_from_attempts` | DEFECT | `test_modelling_findings_review_log.py::test_d4_a_variant_request_is_not_the_items_anchor` | yes | open |
| D5 (MP-27) | `attempts/attempts._try_deterministic_grade` vs `canonical_projection.p0_effective_evidence_mass` | DEFECT (the contract is recorded three times) | `test_modelling_findings_evidence.py::test_d5_a_deterministic_grade_banks_its_whole_attempt_mass` | no for the records; the exemption returns to the owner | records corrected on branch (landing 2); the exemption returns to the owner |
| D6 (MP-28) | `figures/prefetch_model.Model.decide` | DEFECT | `test_modelling_findings_prefetch.py::test_d6_a_decision_logs_a_propensity_its_own_action_could_have` | with 20's model version | open (decision successor: exact propensity by quadrature) |

### D1: the dose report's randomized-offer sequence uses ranges set by the drawn arm

**Evidence.** `offer_effect`'s inner `contrast` passes, per row, `(0, 1/p_v)` when the drawn arm is the variant,
`(−1/p_none, 0)` when it is `none` and `(0, 0)` otherwise; its comment says the range is "fixed by the draw, before
the outcome". The arm is part of the increment, so the range is not predictable; the range known before the row is
`[−1/p_none, 1/p_v]` for every row. At the default propensities (`dose_floor` 0.1: none 0.8, each variant 0.1) the
expected squared half-range is 2.8125 against 31.640625, **11.25 times too small**
(`test_d1_the_ranges_the_report_passes_understate_the_predictable_range`, passing).

**Test.** Seeded null simulation in the test file (300 runs; every arm Bernoulli(0.6), so no effect; the sequence read
every 5 rows from 10 to 200): the sequence ever excludes 0 in **40%** of runs (`assert 0.4 <= 0.05`).

**Consequence.** `dose_report.label` says "tested by randomized offers" when the sequence excludes 0 and agrees with
the curve's sign, so a dose curve with no effect is labelled tested in up to two of five monitored histories (the
AD report's dose lines; the pre-registered gate reads it once at the final n, which is why it never caught this).
Report only; nothing stored.

**Fix.** Pass the predictable range `(−1/p_none, 1/p_v)` on every row (it is then constant, which also fixes ρ for
this caller). **Needs.** No tag; the AD23 pre-registration amendment of observation 8 (owner question 10).
*(Corrected 2026-12-08 after the plan review: the range is not constant (two or three feasible variants give 0.9 or 0.8
on `none`), and with Hoeffding ranges the sequence cannot exclude 0 at n = 200 even for the largest effect (half-width
1.207). The fix is the predictable range in a pre-registered two-sided betting sequence, measured valid (0.7–2.7% null
rejections) and with power (60% at a 0.3 effect and n = 1,000, against 0% for Hoeffding), increments ordered by when
their outcome became known. The live "helps when" lines read the same sequence, so D1 reaches them too.)*
*(Superseded 2026-12-08: the betting sequence was built (A18), reviewed and withdrawn, and the owner chose to retire the
"tested by randomized offers" label instead; amendment A19 and "Landing 3 (monitoring)".)*

### D2: the router weight's posterior with two 28-day bins

**Evidence.** `router_objective/weight.posterior` estimates the variance of the mean score as the CR0 cluster variance
over consecutive 28-day bins (no `G/(G−1)` factor) and enters it in a Normal update as known; with two bins the two
bin totals are equal and opposite, one degree of freedom. The code is exactly spec §8.7's estimator, and the spec
expects `w` to "stay near 0.8 for the first years". `w` sets the live mix between the LLM's and the numeric policy's
suggestions on every reversible boundary.

**Test.** Seeded null simulation (2,000 runs, 100 Gaussian scores with no effect, their mean's variance 1,000 times the
prior's): `w` lands within 0.01 of a bound in **11.15%** of runs (`assert 0.1115 <= 0.05`).
`test_d2_the_simulation_reads_the_codes_estimator` (passing) checks the simulation reads the code's estimator.

**The options, in the same simulation** (`test_d2_what_each_amendment_does_in_the_null_simulation`, passing, pins
these numbers):

| Option | two bins | five bins |
|---|---|---|
| as specified (CR0, Normal, known variance) | 11.15% | 0.25% |
| the `G/(G−1)` factor alone (CR1, still Normal) | 7.4% | 0.2% |
| a `t_{G−1}` reference (CR1 variance, Student-t likelihood, prior kept), on a fixed grid (see the correction) | 0.0% | 0.0% |
| the CR1 variance floored by the i.i.d. variance of the mean (taken, 2026-12-08) | 0.0% | 0.0% |
| a minimum of five bins before the update activates (as specified above it) | 0% (the prior stands) | 0.25% |

The factor halves the collapse but does not fix it; the t reference never pushes `w` to a bound under the null (it is
conservative at two bins: one degree of freedom says almost nothing); a minimum number of bins delays learning by
about twenty weeks and then behaves like the specified rule.

**Consequence.** While two bins hold scores, a noise-only history pins the policy mix at 0.1 or 0.9 in about one run
in nine at this noise level (4–19% across the spec's expected noise range, per the adjudication), and every decision
in that window is drawn from it. Reached once RO5's randomized checks have produced scores in two bins.

**Fix.** A spec amendment (§8.7) to one of the options; recommendation: the `t_{G−1}` reference with the CR1 variance.
*(Corrected 2026-12-08 after the plan review: the t reference's 0.0% above came from a fixed grid that cannot see its
spike; with exact integration it reaches a bound in 0.3–0.6% of null runs, still collapses at two bins near the prior,
and moved `w` in only 8% of runs under a real effect at two bins. The amendment now taken is the CR1 variance floored by
the i.i.d. variance of the mean, `max(V_CR1, s²/n)`: 0.0% of null runs at a bound, 84% moved under the same effect at
two bins, no constant of its own; the options test simulates it in place of the grid t reference. The existing
`prior_zero_variance` fallback applies after the floor (every closed score equal: the prior stands), and the floor's
premise is nonnegative covariance within a window, under which the variance of the mean is at least `s²/n`.)*
**Needs.** It changes live router mixes: a tag (`idempotent_projection`), with the spec amendment.

### D3: the review log chains attempts the live schedule never reviewed

**Evidence.** `review_log_from_attempts` marks `applies_review = False` only for held grades. The live review
(`attempts.attempts`: `reviewed = not held and not variant_request and causal_activity.eligible_for_fsrs`) also skips a
primed attempt (a repair activity), a diagnostic administration and, from mvp-0.61, a variant request
(`replay_reading.withholds_review_as_variant_request`). The FSRS fitter (`fsrs_fitting.review_log_loss`) and the
router's outcome replayer (`field/outcomes`: `predicted_retrievability_by_attempt`) read the log.

**Test.** A review, a primed attempt, a diagnostic probe and a review on one item: the log reports
`{'a2_primed': True}` and `{'a3_probe': True}` where the live schedule applied none.

**Consequence.** Illustration (`test_d3_what_the_extra_reviews_do_to_the_chained_prediction`, passing): the predicted
retrievability at the last review is 0.9852 with the two attempts chained, 0.9207 as the schedule actually stood. The
fitter is trained, and the router's outcome view is built, on stabilities the schedule never had (too high after
primed redos). Reached on every vault with primed redos or probes on practice items.

**Fix.** Mark each observation with the live gate: `classify_attempt_activity(...).eligible_for_fsrs` and the
variant-request rule (from mvp-0.61, so the builder needs the vault's config and the request rows).
**Needs.** The outcome view is DERIVED and rebuilt from the log: a tag with `whole_vault_rebuild`; FSRS fits already
stored stay until the owner refits.

### D4: a variant request is taken as the item's FSRS anchor

**Evidence.** `recall_targets.anchors_from_attempts` (read by `load_anchors`) takes the latest FSRS-eligible attempt per
item; a variant request is an unprimed `self_report` attempt, eligible by class, although from mvp-0.61 it "leaves the
forgetting clock, memory state and due date as they were". The anchor scales the interval to the item's recall target
(`effective_due = anchor + (due − anchor) × ratio(target)`).

**Test.** A review at day 0, then a variant request at day 6: the anchor is the request (`'2026-05-25T12:00:00Z' !=
'2026-05-19T12:00:00Z'`).

**Consequence.** Illustration (review day 0, due day 10, request day 6, default weights): at recall target 0.95 the
effective due is day 7.6 instead of day 4.0 (3.6 days late); at 0.85 it is day 13.6 instead of day 19.1 (5.4 days
early). Reached for items with a recall target other than 0.90 after an easier/harder request.

**Fix.** Leave variant-request attempts out of the anchors from mvp-0.61 (`load_anchors` needs the config).
**Needs.** It changes which items are due (scheduling): a tag; `idempotent_projection` on its own, or with D3 in the
evidence successor's rebuild.

### D5: deterministic grades are documented as exempt from the channel discount; certification applies it

**Evidence.** `_try_deterministic_grade`'s docstring ("grader_confidence 1.0, which the reliability resolver exempts
from the calibration-channel discount"), `grading.deterministic_recognition_grade`'s ("carries no calibration-channel
uncertainty, so a correct pick is a certainty-1.0 observation instead of a cold-channel-discounted one") and
`docs/specs/CHANGELOG.md` P2 ("stays 1 for deterministic/adjudicated grades") all say the exemption exists. The
resolver they name (`recall_coverage.resolve_reliability`) only removes the grader-confidence factor from mastery's
reliability; certification's `p0_effective_evidence_mass` reads the interpretation built with provider
`"deterministic"`, which resolves to the heuristic global prior (certainty 0.696).

**Test.** A correct option-letter pick through the fallback door on a fresh vault: it banks `0.6957788023483953` of
its attempt mass 1.0.

**Consequence.** Every deterministic grade certifies at 0.696 of its mass, like a model grade, contrary to its stated
contract. Fixing it means one correct deterministic pick banks a full unit, which interacts with NEW-5 (whether one
clean cold attempt should certify at all): owner question 12.

**Fix.** Either give deterministic grades a point channel (certainty 1) at interpretation time, or correct the three
records to say they are discounted like any grade. *(2026-12-08, after the plan review: the records are corrected now;
the point channel waits for the owner's certification bar, since alone it would let one correct, possibly guessed,
multiple-choice pick certify a cell, and `dont_know` answers share the `deterministic` source.)* **Needs.** The first changes certification mass derived in replay:
a tag with `whole_vault_rebuild`; the second is DOC only.

### D6: a built prefetch decision can log propensity 0.0

**Evidence.** `prefetch_model.Model.decide` builds on one Thompson draw and logs as the propensity the share of 64
further draws that would build; the deciding draw is not among them.

**Test.** Seeds chosen in a seeded search (both near an EU of 0): a built decision logs 0.0 and an unbuilt one 1.0
(`AssertionError: (0.0, 1.0)`).

**Consequence.** At the test's model, 5 of 3,000 seeds (2.3% of the 215 builds) log a built decision at propensity 0.
No reader weighs by these propensities today (the report averages them); an IPS reader would divide by zero.
Reached near EU 0, on every trigger kind.

**Fix.** Count the deciding draw (`(k + 1[build]) / 65`), which keeps every decision and only corrects the logged
value; or decide by the first of the 64 draws (which changes the RNG use and so the decisions).
**Needs.** With the first fix no decision moves (a logged value of new rows only); bundle it with observation 20's
`prefetch_decision_v3`. *(Changed 2026-12-08 after the plan review: the propensity is computed exactly by quadrature over
the pause logit, the opening logit's Normal CDF inside (checked: 0.07209 against 0.07246 ± 0.00058 from 200,000 draws);
exactly 1 with no measured pause cost; the deciding draw and every decision unchanged. The pooled count would
attenuate rare builds' IPS weights by up to half.)*

## From the review of this plan (C1 to C8)

The outside review of this plan listed defects near the findings that the triage missed; its adjudication
(`modelling-findings-plan-adjudication-2026-12-08.md`, section C) confirmed them as below. Ledger rows MP-29 to MP-36,
open.

| # | Where | Class | Fail-first test | Tag needed | Landing |
|---|---|---|---|---|---|
| C1 (MP-29) | `tutor/tutor_qa._normalize` keeps whitespace runs, so `states_key` and the substring case miss a key shown with other punctuation | DEFECT | `test_modelling_findings_reveal_screen.py::test_c1_a_key_shown_with_different_punctuation_is_stated` | yes (with 16) | decision successor |
| C2 (MP-30) | `adaptive_difficulty/scoring.history_report`: the slopes pool rungs, each drawn presentation counted twice | DEFECT (report) | `test_modelling_findings_history_report.py::test_mp30_the_slopes_read_one_point_per_first_attempt_presentation` | no | untagged follow-up (fixed on branch, landing 2) |
| C3 (MP-31) | `scheduling/review_log.review_log_from_attempts` restarts the elapsed clock at a variant request | DEFECT | `test_modelling_findings_review_log.py::test_c3_a_variant_request_does_not_restart_the_elapsed_clock` | yes (with D3) | evidence successor |
| C4 (MP-32) | `goals/goal_certification.required_capabilities_for_facet` ignores modality | DEFECT (display) | `test_modelling_findings_exam_readiness.py::test_c4_a_facilitating_component_requires_no_capability` | rides with 14 | decision successor |
| C5 (MP-33) | `adaptive_difficulty/state.View.projection` gives two new coupled facets on one item no mutual covariance | DEFECT (coupling on only) | none (needs a coupled multi-facet item) | as 7 and 9 | AD coupling |
| C6 (MP-34) | `attempts/grade_resolution.append_adjudication` stores the blended certainty as `certainty_discount` | DEFECT (column only) | `test_modelling_findings_evidence.py::test_c6_an_adjudications_certainty_discount_is_its_posteriors_certainty` | no | untagged follow-up (fixed on branch, landing 2) |
| C7 (MP-35) | `adaptive_difficulty/dose_report.label` reads a flat curve as positive | DEFECT (production `analyse` and a simulation gate) | none now (`label` removed) | no | removed on branch with the retired label (monitoring landing, A19) |
| C8 (MP-36) | stop and return readers (`stop_coin`, `objective_inputs`) take no upper time bound | latent (no historical caller today) | none | with 11 | decision successor |

The review's C9 (the admission gate's Stage 3 on authored rows) is part of MP-22d; `first_review` set before
`applies_review` (part of its C3) is unread and needs no row.

## Not on the owner's list

A.4 items 15, 17 and 24 were judged not inconsistencies by the verification pass (two documented rules; the hedge is a
grader reading, the tap the learner's own input; the FSRS fitter's streak behaves as described) and item 16 duplicates
observation 1. This triage did not re-open them.

## Proposed landings

Revised 2026-12-08 after the outside review of this plan and its adjudication
(`modelling-findings-plan-adjudication-2026-12-08.md`). Each tagged landing is one successor; what changes no persisted
meaning lands first; the rebuild tag holds only what replay re-derives.

1. **No persisted meaning (landing 1, built on the branch).** 5, 10, 12, 13, 18, 17's comment, 22 (a), (c)'s comment
   and (e)'s comments. Moved out: 21 (to landing 3) and 22(e)'s dead code (left for decisions, see "Landing 1").
2. **Untagged follow-up: stored values, records and report readers** (built as "Landing 2" below; 22(d)'s Stage 3
   left out). 17 as a write-time invariant
   (`shared_certainty_lcb = min(certainty_value, c(posterior))`) with C6 (`certainty_discount = c(posterior)`): no
   computed mass moves (the adjudication's Q5), only new rows' stored columns; D5's three records corrected
   (deterministic grades go through the channel like any grade, until the owner's certification-bar decision);
   22(c)'s slopes filtered to `HISTORY_SUBJECT` and the first-attempt split, with C2; 22(d)'s Stage 3 on composed rows
   (argmax-invariant today). Report and records only; no tag.
3. **Monitoring (untagged, under one AD23 pre-registration amendment).** 8: a fixed ρ-grid mixture, the grid derived
   from each caller's range bounds and pre-registered with that reason, inverted by bisection; D1: the predictable
   range `(−1/p_none, 1/p_v)` per row in a pre-registered two-sided betting sequence (the Hoeffding boundary cannot
   exclude 0 at realistic n), increments ordered by when their outcome became known; C7 with D1. Then re-run the AD
   gates; G-AD3-9's power under the wider mixture boundary is a precondition (else the betting or empirical-Bernstein
   form for the log-loss callers too). Changes the AD report's flags and the "helps when" lines; nothing stored.
   *(Superseded 2026-12-08: the betting fallback was built and withdrawn; as built, amendment A19 uses the fixed
   ρ-grid mixture on the completed prefix for the flags, retires the dose label, and makes the forecast audit's
   intervals descriptive; see "Landing 3 (monitoring)".)*
4. **Evidence successor (tag A, `whole_vault_rebuild`).** 1, 15, 19 (only the KL's and the IRT-off predictive
   variance; `posterior_delta["P_before"]` stays undrifted), D3 with C3 (the live gate's rule per observation and the
   variant request's kept clock), and 21 (retiring `hybrid_keep` rides on the golden line every tag moves); 7 and 9 here
   too if any vault has `learned_coupling` on (AD's tables are DERIVED). Shadow rebuild on copies first: misconception
   statuses, lesson-weight masses, surprise rows (with the restored gate diagnostics keeping the old KL, and the
   miss-cause reference moving), the router outcome view. Risk: the largest blast radius; it is now four derived
   families instead of eight findings.
5. **Decision and serving successor (tag B, `idempotent_projection`).** 11 (one per-decision reader with an upper time
   bound, with C8), 14 with C4 (C4's readers are displays), 16 with C1 (new `SCREEN_VERSION`; must not land between a
   check's commitment and its screen without the screen reading its own version), 20 with D6 (`prefetch_decision_v3`:
   the unseen source's prior and the exact propensity by quadrature, the deciding draw unchanged), D2 (the CR1
   variance floored by the i.i.d. variance of the mean, with the spec §8.7 amendment), D4. Risks: router, selection and
   prefetch golden traces move; it reads landing 4's corrected surprise and lesson-weight state, so it follows it.
6. **AD coupling (untagged if coupling is off everywhere; else into landing 4).** 7 (deduplicate and `np.add.at`), 9
   (greedy symmetric b-matching), C5; record in spec §5.10 that lazy regression stays order dependent beyond one-to-one
   pairs; re-run the coupled AD gates after landing 3.

**Returns to the owner** (each with the safe default in force meanwhile):
- **D5's exemption, with NEW-5's certification bar.** Exempting option-letter grades alone would let one correct
  (possibly guessed) multiple-choice pick certify a cell; default: deterministic grades go through the channel like
  any grade (the records are corrected to say so) until the bar is decided. *Decided 2026-12-08 ("dont exempt"): no
  exemption; closed in "Landing: AD coupling".*
- **22(d)'s separation threshold on composed rows.** The built-in `proof_skeleton` card composes to 0.2267 < 0.25, so
  the switch would refuse every newly generated proof-skeleton family; default: the separation stage stays on authored
  rows (as now) and its xfail stays.

## Landing 1: no persisted meaning (built 2026-12-08, on the branch, not landed)

The orchestrator's ruling on question 3: no, a guard crossing does not put stop into an IH2 contest. Built, each
xfail flipped to a passing test where one existed; no algorithm tag, migration, identity pin or golden moved.

- **5.** `robust_composition.evaluate_selection` zips with `strict=True` and says why the lengths are equal; the
  `noqa: B905` is gone.
- **10.** `router_objective/trace.explain` says stopping was offered past the guard only when the support held one
  (`stop_in_support`); `price.py`'s docstring and spec §8.6 describe the built behaviour (the guard is recorded and
  reported and changes no support). Before: the line appeared in an IH2 contest; after: not there, still where the
  support held a stop (`test_10_...`, both arms).
- **12.** `exam_readiness` reads the item table's `"n"`; the pooled overlay is on the report
  (`ExamReadinessReport.calibration`, not serialized at report level) and on every row (unchanged row shape, which
  the desktop DTO already declares); the bare `except` logs. The CLI prints it. Displayed, at four scored exam
  predictions with Brier 0.025: before, `has_calibration` false, every row's `calibration` null, the CLI silent and
  the desktop without its "calibration overlay present" note; after, `has_calibration` true, each row
  `{"brier": 0.025, "sample": 4}` in the sidecar's report, and the CLI line "Calibration overlay (every past
  practice-exam prediction, pooled): Brier 0.025 over 4 predictions (0 is perfect, 0.25 is a coin flip)."
- **13.** Exam readiness reads each LO's facets through `CanonicalFacetStateReader` and the goal screen's blend,
  now one function (`goal_projection.blueprint_component_recall`). Displayed, a facet at recall 0.9 on one
  capability and 0.2 on the blueprint's: before, Ready 0.855 (facet recall shown 0.9); after, Ready 0.528 (facet
  recall 0.556), the goal screen's number. Nothing persisted or compared read the old number: the report's only
  callers are the CLI command and the sidecar's `exam_readiness` method, and nothing stores it.
- **18.** `record_schedule_refusal_receipt` takes the vault (now a required keyword; all eight callers pass theirs)
  and writes `receipt_version(vault)`: `coldness_receipt_v5` at the head, v4 below the own-disclosure tag as
  before. No reader branches on the label; no identity pin or golden names a refusal receipt (the diagnosis journey
  golden's two v4 receipts are administered receipts below the tag, unchanged).
- **17 (comment only).** `certainty_lcb`'s comment says "Cap"; the LCB behaviour stays for the evidence successor.
- **22 (a), (c), (e).** (a) the EVSI reason keeps its stored name, with a comment that it covers every basis that
  is not live (renaming a stored label is not this landing's); (c) the history report's comment says the slopes read
  every scored row and points at question 8 (the code is unchanged until the owner answers); (e) the fitted-params
  interval, the `EVIDENCE_READING_FIX_VERSIONS` comment, the orphaned `HELP_FOLD_ATTACH` comment, the stale
  below-the-floor wording in `router_objective_switches.py`, `VoiStoppingConfig`, the claim-fixes comment and
  `reschedule_assisted_cold_retry`, and AD's point helpers multiplying by `P.A` (1.0, so bit-identical).

**Moved out.**
- **21.** Removing or retiring `diagnosis.hybrid_keep` drops its line from `tests/goldens/effective_defaults.toml`
  (the golden dumps the live model; `RETIRED_FIELDS` only puts a field back into identity dumps), a golden move this
  landing may not make. Its parameter-registry row would go too. Options for the owner: retire it with that golden
  line removed (a reviewed golden change, no tag: nothing reads it), or wire it (`keep=settings.hybrid_keep`; both
  default to 6, so no behaviour moves at defaults).
- **22 (e), the dead code.** `AttemptEvent.in_passage_kind` is read by replay and tests and feeds AD's reading
  transition, so it is an unwired input rather than dead code (whose fix is AD's: populate it or remove the hook);
  `price.grid_posterior` and `choice_log_likelihood` are tested and documented as "built, serves nothing" (RO4).
  Both are left for a decision rather than deleted here.

## Landing 2: the untagged follow-up (built 2026-12-08, on the branch, not landed)

Nothing here changes persisted meaning: no tag, migration, identity pin or golden moves, and no stored row is
rewritten (adjudicated interpretations are RAW_LEDGER rows that replay reads and never regenerates).

- **17 with C6 (MP-17, MP-34).** `grade_resolution.append_adjudication` now writes, on a new adjudicated row,
  `certainty_discount = c(posterior)` and `shared_certainty_lcb = min(blended certainty, c(posterior))`, both computed
  from the posterior as stored (its canonical JSON read back, so a reader recomputing the certainty gets the same
  float). **What a new row gets that an old row did not:** on a clarification that disagrees with the grade (or a
  full-trust anchor with a spread posterior), a lower `shared_certainty_lcb` (0.294 where an old row stored 0.495 at
  the test's numbers); on any bounded-trust adjudication, `certainty_discount` equal to its posterior's certainty
  instead of the blend. **Who reads the difference:** `EffectiveObservation` reads `shared_certainty_lcb` only through
  `min(1, c_LCB / c)`, which is 1 for both the old value (above `c`) and the new one (equal to `c`); certification's
  `p0_effective_evidence_mass` is `m·min(c, c_LCB)`, the same for both; `field/outcomes` reads `effective_mass`, the
  same for both. For `certainty_discount`, no numerical decision consumer uses it; raw traces, CLI grading receipts, the SQLite inspector and dataset exports (rows and JSONL hashes) differ between old-style and new-style rows, while derived credit and decisions do not (corrected after the branch review; an earlier wording said nothing
  reads it). `shared_certainty_lcb` shows the same way, as stored, on those surfaces. So no
  credit moves: `test_17_the_invariant_moves_no_certification_mass` computes the mass of the new row and of the same
  row with the old blended values and finds them equal. Tests now passing:
  `test_17_an_adjudicated_lower_bound_never_exceeds_its_posteriors_certainty`,
  `test_c6_an_adjudications_certainty_discount_is_its_posteriors_certainty`.
- **D5's records (MP-27).** `attempts._try_deterministic_grade` and `grading.deterministic_recognition_grade` now say
  deterministic grades go through the calibration channel like any grade (the grader-confidence 1.0 removes only
  mastery's grader-confidence factor), and that an exemption is an open owner question decided with the certification
  bar; `docs/specs/CHANGELOG.md`'s P2 entry carries a dated correction. D5's strict xfail stays: it records the
  exemption the owner may still choose.
- **22(c) with C2 (MP-30).** The slopes' loop is now `scoring.version_points` (moved first with no behaviour change,
  commit `e7aac5e5c3`, with a strict xfail), then filtered to `HISTORY_SUBJECT` and the first-attempt split. A report
  only (`report.history_report` is read-only; nothing stores it). Fail-first test, now passing:
  `test_modelling_findings_history_report.py::test_mp30_the_slopes_read_one_point_per_first_attempt_presentation`
  (three points before, one after).
- **Left out: 22(d)'s Stage 3 on composed rows.** It is argmax-invariant in exact arithmetic (each outcome column of
  the composed rows is an increasing affine map of the authored one), but the composed values are floating sums over
  each row's own terms, so two hypotheses tied exactly on an authored column can come out unequal in the last bit and
  the recovered slot can change; an admission (stored, and deciding which probe families are served) could then
  differ. With no benefit today, it waits for the owner's decision on 22(d)'s threshold, where it can move with the
  separation stage.

**Branch review fixes (2026-12-08).** The review of the branch ("land after fixes") asked for three corrections, made
here: the forecast audit's prior sweep (`history_audit._version_points`) now reads the report's population through
`scoring.version_points`, so the sweep at scale 1 is the report's own fit
(`test_mp30_the_forecast_audit_sweep_reads_the_reports_points`, seen failing first: n 2 against 1); D2's plan states
that the existing `prior_zero_variance` fallback applies after the floor and that the floor's premise is nonnegative
covariance within a window, with the options test's helper mirroring the fallback
(`test_d2_constant_scores_leave_the_prior_standing_under_every_candidate`); and the records say accurately what reads
`certainty_discount` (no numerical decision consumer; the raw traces, CLI grading receipts, SQLite inspector and
dataset exports show old-style and new-style rows differently).

## Landing 3 (monitoring): rebuilt 2026-12-08 after the owner's choices, on the branch, not landed

Amendment A19 of `docs/reviews/adaptive-difficulty-ad23.md` (made after the results; it replaces A18, which was built
here first, reviewed adversarially and withdrawn: its betting sequence holds only for one common conditional mean, it
rounded its inversion inward and fabricated an interval when every candidate was rejected, and the dose report's rows
entered in an outcome-dependent order; `modelling-findings-monitoring-design.md`). The owner chose on 2026-12-08: the
two-sided fixed ρ-grid mixture for the comparison flags ("I prefer two sided A"), with G-AD3-9's power condition
recorded as a failing pre-registration, and retiring the dose report's "tested by randomized offers" label ("I prefer
your rec"). The A18 commits stay in this branch's history; their code is replaced.

- **Finding 8 (MP-8), fixed.** `monitoring.confidence_sequence` is the two-sided normal mixture over the fixed grid
  `RHO_GRID` (`10⁻³ · 4^k`, `k = 0..11`, equal weights; `method: normal_mixture_rho_grid_v1`), valid for the running
  average of the conditional means, read at the current `n` (no running intersection), inverted by bisection with the
  rejecting end kept and the endpoints rounded outward; non-finite or out-of-range rows raise `ValueError`. Tests in
  `tests/test_modelling_findings_monitoring.py`: the adverse null at every step (1.4% of 2,000 runs; A7's code 5.5%),
  the outward inversion, the review's counterexamples 1 to 3 (covered; A18 failed 1 and 3), the refusal of invalid
  rows (A18 and A7 both failed it), order invariance, and a non-gating continuous-monitoring null on G-AD3-9's
  twin-forecast design (0.05% to 0.3% per flag, any of five 0.75%, 2,000 runs each). The forecast audit's paired
  intervals are rounded outward (they were rounded to six places, which could move an endpoint inward).
- **D1 (MP-23), closed by retiring the label.** `dose_report.label` and `TESTED` are removed; every recommendation
  and "helps when" line reads "what preceded better recall for you"; `offer_effect` keeps the Horvitz-Thompson effect
  and its fixed-n 95% interval (descriptive) and has no sequence; `OfferOutcome.matured_at` and the report's
  maturation plumbing are removed. Test: `tests/test_ad3_dose_arm.py::test_no_line_is_labelled_tested_by_randomized_offers`
  (a large offer effect and an agreeing curve still give no "tested" line). G-AD3-11's "never labelled tested" holds
  by construction; its coverage condition is still measured (0.945 / 0.93 at floor 0.10, 0.93 / 0.935 at 0.30).
- **C7 (MP-35), removed with the label.** The flat-curve sign comparison lived only in `label`; it is gone rather than
  fixed (production's `points_gain(0)` of about 6e-14 no longer reaches anything).
- **G-AD3-9.** `test_auto_flags_fire_on_synthetic_logs` is a strict xfail (0.75 against 0.80; threshold, 300 attempts
  and 200 seeds unchanged); `test_auto_flags_stay_quiet_when_nothing_is_worse` asserts the null quiet (0.99) and the
  switches. Measured for the record: 0.805 at 325 and 0.845 at 350 on the gate's seeds; on 4,000 independent runs 0.80
  is reached at 318 first attempts read once, at 283 read at every step (Gemini estimated about 325). `g_ad3_9` reads
  the flags once at n = 300 on draws the five flags share (confirmed by reading).
- **Other gates, re-measured:** G-AD3-8 flat reading flag 0.0; G-AD3-7 shrink "correct" 0.0 false flags (passes),
  "wrong" 0.0 flags and 0.45 shrinks (fails as before).
- **Records:** A19 states the estimand per caller, the published results against the local choices (the grid, the
  outward rounding, the refusals), the limits (rows that never complete, regrades), and that the five flags are not
  adjusted for multiplicity. `measure-later.md` entry 7: the flags' power under A19 and whether a one-sided version
  is wanted.

**Review fixes (2026-12-08; review "land after fixes", which reproduced the figures above).**
- **The completed prefix (blocker).** Order invariance holds for a fixed set of rows, not across looks whose rows are
  outcome-selected (held failures with resolved successes gave [0.72, 1.48] against a true 0). The replay now keeps
  ungraded eligible-type attempts as `Events.pending`; `arms.prequential` returns them with the held and unassessed
  attempts as `unresolved`; `monitoring.completed_prefix` cuts the stream before the first unresolved position, before
  any split filter; the comparison flags and field-rule sequences read only that prefix and report
  `prefix: {cut_before, withheld}`. A later grading or regrade of an earlier row restarts the sequence's
  interpretation from it (A19 says so). Cost on a seeded vault: 0 of 5 records withheld with nothing pending; 3 of 4
  with the second grade held. Tests (seen failing on the previous commit):
  `test_08_held_failures_cannot_make_resolved_successes_look_like_harm`,
  `test_08_a_held_grade_in_a_seeded_vault_cuts_the_prefix`, `test_08_completed_prefix_cuts_before_any_split_filters`.
- **The forecast audit's paired intervals are descriptive** (`interval_kind`), complete-case, no anytime-valid claim;
  `test_08_the_forecast_audits_paired_interval_is_descriptive` (seen failing).
- **Numerics fail closed.** Exact sums (`math.fsum`), the mixture in logs and in units of the largest half-range, a
  rejection margin of 10⁻⁹ (NaN never rejects), outward widening by an error bound, the hull intersection, and the
  hull with `certified: False` when no rejecting end can be certified. `test_08_cancellation_and_overflow_fail_closed`
  (`[1e16, 1, −1e16]` now covers 1/3; seen failing) and
  `test_08_the_returned_intervals_match_the_mixture_and_the_exact_inversion_along_whole_paths` (every step of 30
  paths against a 60-digit decimal inversion; seen failing on the previous code, and failing when the sample mean is
  returned at one `n`, the review's mutation).
- **Dose estimates say they are descriptive** (`estimate_kind` on every estimate and subgroup); the spec's
  unconditional "unbiased" is removed. `test_offer_estimates_say_they_are_descriptive_and_complete_case` (seen
  failing).
- **G-AD3-9's xfail covers only the five comparison flags**; `test_auto_flags_stay_quiet_and_the_rule_flags_fire`
  asserts readiness, band-missed and dose-burden power (0.925, 1.0, 0.99) and fails if readiness never fires.
- **Tests read the returned intervals** along whole paths (the counterexamples at every step, the adverse and
  twin-forecast simulations on sampled runs), so the review's n = 13 mutation fails three of them.
- **Wording:** the grid is a locally chosen grid motivated by expected variance scales; "fixed" means before its
  evaluation and use; the betting-fallback prose above is marked superseded; the dose label's retirement rests on the
  constructions evaluated, not an impossibility result. No gate figure moved (re-run).

**Outputs that change (reports only; nothing stored, no decision reads them, no tag):** the AD report's comparison
flags (with `prefix`) and honest lines, the field-rule sequences (`prefix`, `certified`), the forecast audit's paired
intervals (descriptive), `versions.sequence`, the dose report's offer effects (no `sequence`; `estimate_kind`), labels
and "helps when" lines, and the G-AD3-9 and G-AD3-11 records.

## Landing: AD coupling (built 2026-12-08, on branch `fix/ad-coupling`, not landed)

The owner answered on 2026-12-08: `adaptive_difficulty.learned_coupling` is off in every vault ("no learned coupling
is false on all vaults"), and deterministic grades are not exempt from the channel discount ("dont exempt"). So 7, 9
and C5 land untagged with no rebuild, and D5 closes with no code change. No tag, migration, identity pin, golden or
kill switch; no hand-set constant (the matching uses only `MAX_COUPLED`).

- **7 (MP-7).** One `Bank._regression_terms` gives creation and `Bank.virtual` the same regressors and coefficients;
  `virtual` sums a repeated regressor (`np.add.at`) as creation's contractions do. Creation's arithmetic is unchanged
  (the same expressions, factored). `test_07_a_virtual_coordinate_predicts_what_the_created_one_holds`, a strict xfail
  until now, passes (seen failing on the base: 0.2034 against 0.6098).
- **9 (MP-9).** `VaultStructure.kept_pairs`: a greedy symmetric b-matching over the symmetrized pairs (strongest
  first, ties by the pair's ids, kept while both LOs have fewer than `MAX_COUPLED`), computed once per set of proposals
  in force; `coupling(lo)` reads it. Spec §5.10 records the rule and that lazy creation stays order dependent beyond
  one-to-one pairs, measured on the fixed code at the most-coupled grid point: `L` coupled at full strength to `M1` and
  `M2` gives `corr₀(θ_f, θ_g1)` 0.75 unless both `g1` and `g2` exist before `f` (then 0.5303); a one-to-one pair is
  0.5303 either way; observation 9's case is now 0.0 in both orders (the matching drops `L`–`M4`, `L` being full).
  Tests: `test_09_the_prior_correlation_of_two_coupled_facets_does_not_depend_on_creation_order` (strict xfail until
  now; seen failing on the base), `test_09_the_matching_is_symmetric_and_capped_and_keeps_the_strongest_pairs` (new,
  seen failing on the base), `test_09_a_proposal_in_force_later_changes_the_matching_only_from_its_time` (new; passes
  on the base too, a guard on the per-time cache).
- **C5 (MP-33).** `Bank.virtual_after`: `View.projection` virtualizes an item's missing facets and cells in the order
  one answer creates them (sorted facets, each facet then its cell), each regressed on the existing coordinates and on
  those before it, carrying the loadings on their own parts; the extra variance sums those loadings' squares. Without
  an earlier regressor it is `virtual` exactly, and the accumulation runs in the old order, so every prediction that
  does not involve two new coupled coordinates is the same float. Test (new, seen failing on the base):
  `test_c5_two_new_coupled_facets_on_one_item_carry_their_mutual_covariance` (the prediction equals the one after
  `View.ensure`, to 1e-9).
- **D5 (MP-27), decided.** `test_d5_a_deterministic_grade_goes_through_the_calibration_channel` replaces the strict
  xfail that encoded the exemption: a correct option-letter pick banks 0.6958 of its attempt mass. The records were
  corrected in landing 2; nothing else changes.

**Untagged is safe: coupling off changes nothing.**
- `test_with_learned_coupling_off_the_coupling_landing_is_never_reached`: on a seeded vault with an adopted coupling
  version and answers, with `learned_coupling` off the rebuild, the snapshot and predictions (a probe on two new
  facets included) never reach the matching (no pair kept), the regression (no coefficients) or the chain; with it on,
  the same vault reaches the matching and the regression (the control).
- Across commits (a scratch run, not tracked): three seeded vaults (coupling off by default; an adopted adversarial
  version then switched off; the same left on) were built once, then replayed on copies under the base's source
  (`origin/main` `65837ad0f5`) and the branch's. `ad_attempt_trace` and `ad_state` (12 and 3 rows), the snapshot's
  `state_hash`, and 51 predictions per vault (every view, every item, and two probes on not-yet-created facets)
  are byte-identical in all three; the coupled vault does not reach the changed cases (one facet per LO, two LOs).
- `tests/test_identity_pins.py` and the goldens (`test_due_queue_golden`, `test_golden_path_assessment`,
  `test_diagnosis_journey_golden`, `test_effective_defaults_golden`) pass unchanged, with the 92 test files the change
  reaches (`scripts/affected_tests.py`): no pin, golden or snapshot was rewritten.

**Review fixes (2026-12-08).** The branch review ("land after fixes"; it found coupling-off output byte-identical in
500 projections, 168 updates and a replay) asked for two:
- The coupling-off test now tests equality: `test_with_learned_coupling_off_ad_computes_the_base_codes_bytes` replays
  a fixed synthetic history with coupling off (its structure coupled in every way this landing changed: an LO named
  by five, two partners sharing a facet, items on two coupled facets) and compares 68 digests (every view's state
  hash, the serialized state rows and trace, and the float64 bytes of projections and predictions of five probes:
  missing multi-facet coordinates, partially existing ones, new cells on existing facets, a fully existing item) with
  `tests/goldens/ad_coupling_off.json`. The golden was written by the base code (`origin/main` `65837ad0f5`'s `src`
  first on the path, `python -m tests.ad_coupling_off_golden_helpers --write`), so it pins the base's own arithmetic
  rather than a reference re-implementation of it; the branch reproduces all 68 exactly. A one-ULP increase of the
  projection's extra variance fails it (42 projection and prediction digests move). With coupling on, the same history moves 9 of
  the 68 digests between the base and this branch, so the fixture reaches the changed cases. The counters stay.
- The matching cache keeps only the latest proposal boundary's matching (an earlier time recomputes);
  `test_09_the_matching_cache_keeps_one_matching_whatever_the_proposal_history` (400 proposals, 605 queries forward
  and back) checks every result against an uncached structure and that one matching is held (seen failing on the
  previous commit, whose cache held one per boundary).

**With coupling on: which simulation gates move.** Instrumented at small n, only G-AD3-7 reaches a changed case, and
only 9's (the matching differs from per-LO truncation in the `noisy` and `wrong` proposals and the shrink's `wrong`
proposal); no AD simulation repeats a regressor (one facet per LO) or chains two new coupled coordinates, and every
other gate's coupling structure is unchanged. Re-measured at the gates' own sizes, before and after:
- G-AD3-7 practice, `wrong`: the unrelated LO's first-attempt excess +0.2296 → +0.2250 nats (still > 0.02, the
  gate's strict xfail stays, its reason updated), band-hit difference −0.0053 → −0.0087 (≥ −0.03, holds); the mates'
  log-loss difference −0.0135 → −0.0136.
- G-AD3-7 practice, `noisy`: unchanged to the last digit (+0.0265 nats, band hits +0.0087; the changed pair touches
  no measured LO).
- G-AD3-7 shrink, `wrong`: the weight on `χ_C = 0` reaches 0.5 within 100 first attempts in 45% of seeds (47% before;
  < 80%, the strict xfail stays, its reason updated); the flag fires in none, as before.
- The other G-AD3-7 cases (practice and reading with the correct proposal, the shrink's correct proposal) do not reach
  the change; the shrink's correct case was re-run and passes as before.

## Questions for the owner

1. **Tags for this stage.** Two successors (evidence with a whole-vault rebuild; decisions with an idempotent
   projection), or one? Recommendation: two, in that order, so each shadow report reads one kind of change.
2. **AD coupling (7, 9).** Is `adaptive_difficulty.learned_coupling` on, or about to be, in any vault? Recommendation:
   if not, land 7 and 9 untagged before it is ever turned on; if yes, fold them into the decision successor.
3. **Runaway guard (10).** (Answered 2026-12-08 by the orchestrator: no; built in landing 1.) Should a guard crossing put stop into an IH2 contest's support (overriding "a stop can't
   take a follow-up's place")? Recommendation: no: keep the built behaviour, fix the why-line, and amend §8.6's
   sentence to say the soft-budget frame already offers stop at every reversible boundary and the guard is recorded
   and reported.
4. **Stop acceptance scope (11).** Should a plan-complete end with no stop decision count as an accepted offered stop?
   `_stop_accept` counts it, `stop_coin` cannot (no trace, no gain). Recommendation: count per stop decision only,
   in both, so the Beta and the κ₀ likelihood describe the same offers.
5. **Bounded-trust clarifications (17).** What should a learner clarification's mass discount be? Recommendation: keep
   the LCB a lower bound (cap at the posterior's certainty, read-time for stored rows), so a disagreeing clarification
   is discounted at least as much as an agreeing one; a trust-weight discount stated outright is the alternative.
6. **Confidence sequence (8).** May the AD23 pre-registration be amended to a data-free ρ? Recommendation: a fixed
   discrete mixture over a ρ grid (time-uniform at every n, adapts to scale); record it as a new amendment made
   after the reported results, as amendment A7's successor.
7. **Surprise history (19).** Should past attempts' surprise rows be recomputed by the rebuild, or keep their recorded
   values with only new attempts changing (the fix gated on each attempt's recorded tag)? Recommendation: recompute
   (the evidence successor's whole-vault rebuild does it anyway; follow-ups already queued are kept by the gate
   records replay restores), so the learned follow-up thresholds are fitted to one definition.
8. **History report slopes (22c).** First-attempt split (as the comment says) or all scored rows (as the code does)?
   Recommendation: first-attempt split, like the rest of that report.
9. **Probe admission gate (22d).** Should the separation stage read the grader-composed rows? Recommendation: yes,
   since every live use reads them; it changes only future admissions.

10. **The dose report's sequence (D1).** Fold D1 into question 6's amendment (the predictable range per row, which
    also makes ρ constant for that caller)? Recommendation: yes, one amendment for both.
11. **The router weight's variance (D2).** Which amendment of spec §8.7: a `t_{G−1}` reference with the CR1
    variance (0.0% of null runs at a bound at two bins in the simulation), the `G/(G−1)` factor alone (7.4%), or a
    minimum of five bins before the update activates (the prior until then, 0.25% after)? Recommendation: the t
    reference with CR1.
12. **Deterministic grades and the channel (D5).** Are option-letter grades exempt from the calibration channel, as
    three records say (then one correct pick banks a full unit of mass, which NEW-5's question about the certification
    bar must also settle), or discounted like any grade (then the records are corrected)? Recommendation: exempt them,
    decided together with NEW-5's bar ("two distinct surface groups" stated explicitly if that is the intent).
13. **Prefetch propensities (D6).** Count the deciding draw (decisions unchanged) or decide by the first of the 64
    draws? Recommendation: count the deciding draw.

### Answers in force (2026-12-08)

The owner took the recommended answers, after an outside review (owner, 2026-12-08). The review and its adjudication
(`modelling-findings-plan-adjudication-2026-12-08.md`) changed some of them; each is recorded here with its reason.

1. **Tags.** Changed after the outside review: two tags, but the rebuild tag holds only what replay re-derives (1, 15,
   19, D3, and 21's golden line; 7 and 9 if coupling is on anywhere); 16 and D4 move to the decision successor and 17
   to an untagged landing (see "Proposed landings").
2. **AD coupling.** Changed after the outside review: 9's fix is a greedy symmetric b-matching (the "either side's top
   three" variant would break the three-partner cap), the spec records that lazy regression stays order dependent
   beyond one-to-one pairs (measured 0.75 against 0.53), and if any vault has coupling on, 7 and 9 go into the
   evidence successor's rebuild (AD's tables are DERIVED), not the decision successor. Whether coupling is on anywhere
   remains a fact for the owner to state; the plan covers both cases.
   *Owner, 2026-12-08: "no learned coupling is false on all vaults": `learned_coupling` is off in every vault, so 7, 9
   and C5 land untagged with no rebuild ("Landing: AD coupling").*
3. **Runaway guard.** Recommended answer taken (orchestrator, 2026-12-08); built in landing 1.
4. **Stop acceptance scope.** Recommended answer taken, owner 2026-12-08, with the review's additions: the shared
   per-decision reader takes an upper time bound, and the scope is stated (the acceptance Beta counts every stop that
   names a decision; the κ0 likelihood only traced stops, since it needs each trace's gain).
5. **Bounded-trust clarifications.** Changed after the outside review: the cap moves no computed mass (certification
   mass is `m·min(c, c_LCB)`, so a disagreeing clarification already banks `m·c(post)`, 0.294 against an agreeing
   one's 0.760); the triage's stated consequence was wrong. 17 becomes a write-time invariant with C6, untagged, no
   rebuild. No new trust-discount rule is introduced; none is asked for.
6. **Confidence sequence.** (Owner, 2026-12-08, after A18 was withdrawn: "I prefer two sided A": the fixed ρ-grid
   mixture, G-AD3-9's power condition recorded as failing at 0.75; amendment A19, "Landing 3 (monitoring)". Before
   that the A18 betting fallback was built and withdrawn; the text below, with its betting fallback, is superseded,
   and the grid is a locally chosen one motivated by expected variance scales, not derived from the range bounds.)
   Recommended answer taken, owner 2026-12-08, made precise: the grid is derived from each
   caller's range bounds and pre-registered with that reason, inverted by bisection; the mixture's boundary is 14–19%
   wider than the oracle ρ, so G-AD3-9's power is checked before the amendment is locked, with a betting or
   empirical-Bernstein sequence as the fallback.
7. **Surprise history.** Recommended answer taken, owner 2026-12-08, with the review's limits: only the KL's and the
   IRT-off predictive variance change (`P_before` stays undrifted, the lesson weight reads it), and the shadow rebuild
   reports the restored gate diagnostics' old KL and the miss-cause reference.
8. **History report slopes.** Recommended answer taken, owner 2026-12-08, with the review's addition: the slopes also
   read only `HISTORY_SUBJECT` (each drawn presentation was counted once per rung; C2, MP-30).
9. **Probe admission gate.** Changed after the outside review: not switched now. Stage 3 moves to composed rows
   (argmax-invariant today); the separation stage stays on authored rows because the built-in `proof_skeleton` card
   composes below the 0.25 threshold; the threshold on composed rows returns to the owner.
10. **The dose report's sequence.** (Owner, 2026-12-08: "I prefer your rec": the "tested by randomized offers" label
    is retired, amendment A19; the A18 build of this answer was withdrawn.) Changed after the outside review: the predictable range is not constant (two or
    three feasible variants), and with Hoeffding ranges the sequence cannot exclude 0 at n = 200 even for the largest
    effect; D1 uses the predictable range in a pre-registered two-sided betting sequence (measured valid, with power),
    under the same amendment as 8. D1 also reaches the live "helps when" lines, not only `label`. *(This betting
    route is superseded by the owner's answer above.)*
11. **The router weight's variance.** Changed after the outside review: the t reference is rejected (with exact
    integration it still collapses at two bins near the prior, which this triage's grid hid, and moved `w` in 8% of
    runs against 84% for the floor under a real effect at two bins); D2's amendment is the CR1 variance floored by the
    i.i.d. variance of the mean (no constant of its own; the `prior_zero_variance` fallback applies after the floor; the
    premise is nonnegative covariance within a window). The review's ν0 = 4 shrinkage and effective-bin gate are not
    adopted (hand-set constants).
12. **Deterministic grades.** Changed after the outside review: not exempted now (one correct, possibly guessed,
    option-letter pick would certify a cell). Safe default taken: the three records are corrected to say deterministic
    grades go through the channel like any grade; the exemption returns to the owner with NEW-5's certification bar.
    D5's xfail stays as the record of the documented-but-absent exemption until that decision.
    *Owner, 2026-12-08: "dont exempt". Deterministic grades are not exempt from the channel discount; the code was
    right as it is, and D5's strict xfail became a passing test asserting the discount ("Landing: AD coupling").*
13. **Prefetch propensities.** Changed after the outside review: the logged propensity is computed exactly by
    quadrature (checked against 200,000 draws), the deciding draw and every decision unchanged; with no measured
    pause cost it is exactly 1. The triage's pooled count `(K + A)/65` would attenuate rare builds' IPS weights by up to
    half.

## What could not be established here

- (Answered by the owner on 2026-12-08: `learned_coupling` is off in every vault.) How many registry misconceptions have discrimination rows
  (15), how often generated checks have one-long-word or repeated-token keys (16), how often a guard crossing meets an
  IH2 contest (10) or blueprints carry facilitating `any_of` components (14): each needs the owner's vaults, which
  this stage does not open. The frequencies above are therefore stated as conditions, not counts.
- Whether `DiagnosisSettings` reaches a compared identity (21): to be checked by the landing that retires the field.
- The live size of 8 in the AD report itself: the simulation bounds the loss under a stylized range drift; the real
  ranges' drift depends on how forecasts' confidence evolves in a vault.
