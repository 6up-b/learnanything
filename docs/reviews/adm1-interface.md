# ADM1: predecessor interfaces and an unread memory fold

Base/tip commit: `a45c878b270a1960442f80c32d7f31e69380529d`, branch
`adm/adm1-interface`, algorithm mvp-0.77, migration head 276. Built in the working
tree, awaiting the orchestrator's landing; this worker cannot update this linked
checkout's index. No commit was attempted.

## Read these judgment calls first

1. **The memory fold takes resolved FSRS ratings as values.** The live rule
   `attempts.attempts.fsrs_rating_for_attempt` lives in an evidence writer. A
   direct import from the fold failed AD's A2 import contract. That import was
   removed, with no contract exception. `MemoryAttempt.rating` must be supplied
   from that live rule, with the resolved revision's rubric and hint policy;
   the fold tests prepare its inputs through the actual rule, including a hint
   cap. ADM2a must arrange that resolution outside AD's forbidden dependency,
   or extract the live rating helper into an allowed pure leaf. There is no
   duplicate rating implementation and no production adapter yet.
2. **Three names, predecessor decisions.** Measure and learn both retain D10,
   including consumption of an ineligible first surface. Score also retains
   D10 and requires a bound presentation. The scorer still applies its own
   receipt validity, time, pre-exposure and pending checks first. Historical
   inputs remain scoreable. No repeat becomes newly eligible.
3. **L6 returns the existing AD trace row.** It does not add a row to
   `decision_records`, expand trace detail, or claim that marginal summaries
   suffice to reconstruct the full joint posterior. Full replay still needs
   the event inputs, settings and prior state.
4. **The fold's admitted flag means material visibility.** It does not mean AD
   measurement eligibility. Graded repeats contribute; protected and ungraded
   rows do not. It invents no separate held/primed/assistance discount. Its
   caller supplies today's corrected ratings and material admissions.
5. **L4.5's slot/commission split is separate.** The L4 review already found
   `run`/`View.observe` callable with values. This brief extracts the
   per-attempt boundary and its record; it does not change the slot decision.

## What moved and what ADM2a can call

- `replay.update_attempt(view, attempt, settings, trace=...) -> AttemptUpdate`
  takes an in-memory `View`, `AttemptEvent` and `ReplaySettings`. It mutates
  only that view, as `View.observe` already does, and returns the view, the
  numerical `UpdateRecord`, and the existing trace row (or None). It handles
  subject and LO views, exclusions, disabled updates and trace suppression.
  LO observations still drop loadings and in-passage learning. `run` retains
  claim application, ordering, observer calls, bookkeeping and window closure;
  its existing writer writes the returned rows.
- `outcomes.eligibility(...) -> Eligibility` takes resolved booleans, attempt
  type and `AttemptFacts`, returning score/measure/learn answers with reasons
  plus the outcome category. `load_events` preserves lazy assessment, mass and
  outcome resolution, then calls this function. Surface consumption remains
  before admission. `AttemptEvent.eligibility` projects the three answers from
  the old fields; it is a property, not another fingerprinted dataclass field.
  `run` and `update_attempt` read measure/learn; `scoring.score_rows` reads score.
- `memory.memory_fold(attempts, weights, *, served_at, as_of) -> MemoryFold`
  takes `MemoryAttempt` values (id, time, item id, surface group, resolved live
  FSRS rating or None, material admission). It returns item and surface
  `FoldState`s with FSRS state, last review time and review count, together with
  the existing FSRS weights digest, `Cutoff.ad_replay(as_of)` and serve time.
  All weights are supplied; no default or fitted weights are read. FSRS's
  `apply_review` owns every transition. Stable chronological sorting preserves
  the supplied application order among equal-time reviews. The replay horizon
  is inclusive; reviews must additionally be strictly before the serve.
  Singleton surface state equals item state; ADM2a must omit its redundant
  family predictor term. Retrievability reads will use RE2's existing function.

The fold is imported by no production module, directly or transitively,
including function-local imports. The reachability test includes untracked
source files. It is not exported by the package initializer and neither
serving nor replay calls it. Its digest and policy therefore enter no existing
fingerprint, persisted row or cache key.

## AST and call-graph record

Comparison used the base commit's source from this checkout and `ast.dump`
without locations. No source-text assertion was added to the behavioral tests.

| Function/class | Comparison and call-graph change |
|---|---|
| `load_events` -> `outcomes.eligibility` | The ordered chain remains type, repeat, held, current epoch unassessed, zero mass, missing inputs, category exclusion. Current-epoch and mass reads remain short-circuited at the same gates; `AttemptFacts` construction is unchanged. The new earlier inputs-excluded expression reads only an already-resolved string, item reference and plain dict. All other loader work stays in place. |
| `run` -> `update_attempt` | The same `View.observe` calls, arguments and order: subject, new LO's claims if needed, LO. The LO's explicit `in_passage_kind=None` equals the former omitted default; `learn` remains true exactly when the old updates branch ran. `_mixture` and `observation_kl` are AST-identical. The subject record now builds before the independent LO update; neither LO update nor bookkeeping changes anything that record reads. Trace rows still append subject then LO. Exclusion rows also come back from the core. |
| `AttemptEvent` | Only the derived eligibility property was added; all dataclass fields/defaults are unchanged. The events fingerprint function is AST-identical. |
| `score_rows` | The sole change is `attempt.eligible` -> `attempt.eligibility.score.eligible`. At this point the presentation is already bound and in `by_presentation`, so the values agree. Every receipt branch and written field is unchanged. |
| `Eligibility.resolved`, `eligibility`, `update_attempt`, `MemoryAttempt`, `FoldState`, `MemoryFold`, `memory_fold` | New interfaces; the fold has no predecessor AD caller to move. Its call graph is cutoff/clock, weights digest, and FSRS review arithmetic, with no store, writer, model client or clock-now read. |

All existing definitions in `outcomes.py` are AST-identical. In `replay.py`
only `AttemptEvent`, `load_events` and `run` changed among existing definitions;
in `scoring.py` only `score_rows` changed. The numerical model, priors, state
transitions, selection, serve receipts, writers and serialization functions
are untouched. There is no tag, migration, config field, prompt, switch or
new model parameter. ADM0 selected no rho support, LO value or warmth ladder;
none is selected here either.

## Byte and behavior evidence

- A scratch comparison loaded the exact predecessor replay alongside this
  tree. **64 cases** crossed updates, trace, KL reporting, joint rating/timing,
  coupling and observer presence. Each used four categories, an excluded
  repeat, a claim and loaded facets. Sorted JSON bytes for all state rows and
  traces, event fingerprints, and observer-visible state/context matched.
- A second scratch comparison used a local synthetic plan with three served
  grades (success, failure, help before work) and an unbound repeat. Both
  loaders produced the same fingerprint and both scorers the same rows.
  Predecessor rebuild, current rebuild, and a second current rebuild left
  **all 539 rows in all 427 tables identical**. This included 2 `ad_state`,
  7 `ad_attempt_trace`, 15 `item_forecast_scores`, 19 `forecast_receipts`,
  3 `item_serve_inputs` and 4 `ad_selections` rows. JSON columns were compared
  as their stored strings, with no normalization or ignored columns.
- The existing identity pins and AD replay tests were not edited. No golden
  or ratchet ceiling was regenerated or raised. Test results are below.
- The prospective structure sweep included the new module even though the
  index cannot be updated: cycle and long-function ceilings held. New tests
  contribute **0 private patch sites and 0 source-text assertions**.

These are synthetic proofs and unchanged computation/serialization paths,
not a claim to have opened or compared owner vaults.

## Tests and assertion changes

New plain-value tests cover exclusion precedence, every eligible type and
outcome category, priming, help timing, missing outcomes, unbound scoring,
D10 after an ineligible first surface, numerical update and returned records
in both views, optional joint factors, exclusion records, disabled updates,
trace suppression, separate item/family gaps, rating caps, current corrections,
protected-row removal, ungraded rows, equal/future times, singleton keys,
tie ordering, explicit weights/digest, empty histories and unreadability.

No existing test assertion changed. An initial assertion in the new update
test incorrectly expected every requested joint update to have unsupported
KL; it was corrected to require numeric KL for censored outcomes, because
the existing bank drops rating/timing and performs a rank-one update there.
The new literal item builder initially omitted required creation/update
timestamps; fixed without changing an assertion. The misleading existing
`primed_unbound` reason for missing correctness is preserved and filed as
ADM1-1 in the bug ledger.

## Commands and results

Every Python/test/lint command used the prescribed empty-environment venv
wrapper, scratch HOME/config/tmp, and every pytest command used
`python -m pytest -q -n 1 -p no:cacheprovider` with explicit files. No uv,
network, live model, GUI, systemd, bubblewrap, index write or commit.

`P` below is exactly:

```sh
env -i PATH="$PWD/.venv/bin:$PATH" HOME="$PWD/.codex-scratch/home" CODEX_HOME="$PWD/.codex-scratch/codex" \
  LEARNLOOP_CONFIG_DIR="$PWD/.codex-scratch/cfg" LANG=C.UTF-8 TMPDIR="$PWD/.codex-scratch/tmp"
```

`T` is `P python -m pytest -q -n 1 -p no:cacheprovider`.

| Command | Result |
|---|---|
| Base: `T tests/test_identity_pins.py tests/test_ad2_model.py` | `393 passed in 21.31s` |
| First extraction: same command | `393 passed in 21.73s` |
| First plain-value run: `T tests/test_ad_eligibility.py tests/test_ad_attempt_update.py tests/test_ad_memory_fold.py` | `7 failed, 96 passed in 8.32s`; six item-builder timestamp errors and the censored-KL assertion corrected above |
| Those three files plus identity pins and AD model, after correction | `496 passed in 33.25s` |
| `T -m 'not arc_close'` with the AD batch listed below | `1 failed, 951 passed, 3 skipped in 423.57s`; the failure is the socket-dependent test named below, not runnable here |
| Final `T` with the 14 files listed below, including the final exclusion-record and in-passage cases | `613 passed in 103.39s`; pins, all five golden files, architecture, layout and structure ratchets unchanged and green |
| `P python .codex-scratch/proof.py` | `predecessor/current state, trace, fingerprint and observer bytes: 64 cases identical`; AST inventory as above; new coupling counts both 0; prospective structure ceilings held |
| `P python .codex-scratch/storage_proof.py` | `every stored row: 427 tables, 539 rows identical; second rebuild identical` |
| Initial `P lint-imports --no-cache` with direct rating-writer import | `Contracts: 54 kept, 1 broken.`; the forbidden import was removed, no contract was changed |
| Final `P lint-imports --no-cache` | `Contracts: 55 kept, 0 broken.` |
| `P ruff check --exclude .codex-scratch`; then `P ruff check` after removing the scratch Python files | `All checks passed!` |
| `git diff --check` | exit 0, no output |

An initial unredirected duplicate baseline run's terminal result was not
retained; the captured baseline above completed before edits. The initial
unqualified ruff run included the scratch predecessor source and reported
two B008 findings there (the copied file does not receive the production
path's lint exemptions). Production and test files had no ruff findings.
Scratch scripts and logs are removed after recording these results.

The final batch ran after the exclusion-row assembly was moved into
`update_attempt` (that small move happened during the earlier AD batch).
The 64-case and all-table comparisons also include that final move. No
existing test assertion or golden was edited:

```text
tests/test_ad_attempt_update.py tests/test_ad_eligibility.py
tests/test_ad_memory_fold.py tests/test_identity_pins.py tests/test_ad2_model.py
tests/test_due_queue_golden.py tests/test_grade_application_golden.py
tests/test_diagnosis_journey_golden.py tests/test_synthesis_tail_golden.py
tests/test_effective_defaults_golden.py tests/test_one_retrievability.py
tests/test_architecture.py tests/test_test_layout.py tests/test_structure_ratchets.py
```

The AD batch used these explicit files:

```text
tests/test_ad1_attempt_columns.py tests/test_ad23_migration.py
tests/test_ad23_inversion.py tests/test_ad1_outside_and_cli.py
tests/test_ad23_intent_compose.py tests/test_ad1_migration.py
tests/test_ad23_fix_review.py tests/test_ad23_fix_r9.py
tests/test_ad23_fix_r8.py tests/test_ad23_fix_r7.py
tests/test_ad23_fix_r6.py tests/test_ad23_fix_r5.py
tests/test_ad23_contract.py tests/test_ad1_send_guard.py
tests/test_ad1_fix_round9.py tests/test_ad1_reading_opportunities.py
tests/test_ad1_codex_review_fixes.py tests/test_ad1_fix_round8.py
tests/test_ad1_fix_round5.py tests/test_ad1_codex_rereview_fixes.py
tests/test_ad1_fix_round7.py tests/test_ad_protected_tables.py
tests/test_ad1_fix_round6.py tests/test_ad1_fix_round4.py
tests/test_ad_protected_readings.py tests/test_ad_projection.py
tests/test_ad3_reading.py tests/test_ad23_successor.py
tests/test_ad_memory_simulation.py tests/test_ad3_monitoring.py
tests/test_ad23_sim_smoke.py tests/test_ad3_dose_arm.py
tests/test_ad2_serving.py tests/test_ad23_pool_membership.py
tests/test_ad_guard_reachable_reads.py tests/test_ad2_model.py
tests/test_ad23_t1_routes.py tests/test_ad_guard_offer_receipts.py
tests/test_ad23_owner_decisions.py tests/test_ad3_relatedness.py
tests/test_ad_guard.py tests/test_ad_denial_log.py tests/test_ad_epoch.py
tests/test_adaptive_difficulty_ad1.py tests/test_ad3_subject_view.py
```

**Not runnable here:**
`tests/test_ad23_t1_routes.py::test_inside_an_ad_operation_no_route_asks_and_no_grant_serves`:
its `FakeChatGPT` starts a `ThreadingHTTPServer`, and socket creation raises
`PermissionError: [Errno 1] Operation not permitted`. No retry or workaround.
The three owner-vault cases in `test_ad23_successor.py` are skipped because
the owner lane is off; the isolated environment supplies no owner-copy path.
Registered arc-close simulations are excluded, including
`test_ad_memory_simulation.py::test_registered_experiment`; `test_ad23_sim.py`
is entirely arc-close and was not run.

## Open questions and limits

- ADM2a must settle the rating-helper boundary described first, the source of
  ratings when a historical revision is missing, and whether held grades
  belong in the proposed graded/material-admitted memory population.
- Score eligibility here is conditional on a valid bound receipt; it does
  not certify a receipt exists. ADM2a's frozen-every-presentation changes,
  EPp receipt adoption, primed-repeat rule and new score interpretation belong
  together with the joint effects successor.
- The existing missing-outcome diagnostic needs its successor fix (ADM1-1).
- ADM0's sign wording, unselected supports, prior sensitivity and weak
  identification remain owner decisions. No retained coefficient or family
  effect is implemented in this step.
- Owner-data comparisons, full landing/durability gates and the registered
  arc-close simulations are not run here. Generated vault references and
  CLAUDE.md are untouched. The orchestrator commits and reruns landing with
  the new files in the index.
