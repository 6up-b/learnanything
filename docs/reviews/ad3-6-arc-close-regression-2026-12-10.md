# G-AD3-6 on the arc-close gate: a shifted seed stream (2026-12-10)

Diagnosis first (sections 1 to 6), then option A built on the coordinator's instruction (section 7). No pass
set, threshold or seed was changed. Worktree
`learnanything-adsim`, branch `fix/ad3-6-arc-close`, at origin/main `b6663a910f`. Every run below was one pytest (or
one scratch script) at a time, `-n 3` or three processes, in a 5 GB scope. No model call; no vault opened.

## 1. What fails

`tests/test_ad23_sim.py::test_hyperparameters_learned_on_synthetic_vaults` (G-AD3-6, synthetic part, marked
`arc_close`) at the tip: **5 failed, 8 passed, 23 xfailed** (140.8 s). The five are not all of one kind:

- **Four points in the pinned pass set `_G_AD3_6_PASS` now fail** `half_mass_80pct` (at least half the posterior
  weight on the generating point and its neighbours in at least 80% of 25 seeds): `0.75/0/0.25`, `1.5/0/0`,
  `1.5/0.5/0`, `2.25/0.25/0.25`.
- **One point outside the pass set now passes**: `1.5/0.25/0.5` is a strict xfail, and it is reported as
  `[XPASS(strict)]` (share 0.92 against 0.80).

Per point (`mean_mass` / share of seeds with mass at least 0.5), at the last good commit and at the tip, from a scratch
script that calls `ad_synthetic.hyperparameters_learned` with the gate's own seed string (`g-ad3-6:<point>`). The tip
column equals the test's own assertion messages wherever the test prints one:

| Point | In pass set | Last good `02bdc617ec` | Tip `b6663a910f` | Tip verdict |
|---|---|---|---|---|
| 0.75/0/0.25 | yes | 0.7234 / 0.84 | 0.7030 / **0.76** | fails |
| 0.75/0.25/0.25 | yes | 0.7540 / 0.84 | 0.7199 / 0.84 | passes |
| 0.75/0.5/0.25 | yes | 0.6929 / 0.80 | 0.7092 / 0.92 | passes |
| 1.5/0/0 | yes | 0.7681 / 0.88 | 0.6053 / **0.64** | fails |
| 1.5/0/0.25 | yes | 0.8657 / 0.96 | 0.8293 / 1.00 | passes |
| 1.5/0.25/0.25 | yes | 0.8570 / 1.00 | 0.9095 / 1.00 | passes |
| 1.5/0.5/0 | yes | 0.6039 / 0.80 | 0.5747 / **0.76** | fails |
| 1.5/0.5/0.25 | yes | 0.8524 / 0.92 | 0.8622 / 0.96 | passes |
| 1.5/0.75/0.25 | yes | 0.7517 / 0.88 | 0.7697 / 0.84 | passes |
| 2.25/0/0.25 | yes | 0.6791 / 0.88 | 0.6326 / 0.80 | passes (exactly at the bound) |
| 2.25/0.25/0.25 | yes | 0.6574 / 0.84 | 0.6476 / **0.68** | fails |
| 2.25/0.5/0.25 | yes | 0.7010 / 0.84 | 0.6524 / 0.88 | passes |
| 1.5/0.25/0.5 | no (strict xfail) | 0.6439 / 0.72 | 0.6614 / **0.92** | XPASS(strict) |

At the last good commit the pass set is exactly the twelve points at or above 0.80, as `adaptive-difficulty-ad23.md`
§3.1 reports (2026-10-19, `2778e23fe5`); three of them sit on the bound (0.80) and five more one seed above it (0.84).

## 2. The first bad commit

Main's first-parent history follows whichever branch was pushed, so the bisect ran on it first and then inside the
merge it found. Each step ran only this test (`step.sh <sha>`: detached checkout in the worktree, then the one test):

| Commit | What | Result |
|---|---|---|
| `1fcce2517e` (Nov 10) | A6's arc-close lane, recorded in `refactor-a6.md`: 24 passed, 36 xfailed for the whole lane | recorded good |
| `65837ad0f5` | first parent of the AD coupling landing, on main's first-parent line | 12 passed, 24 xfailed |
| `5ad878c459` | the AD coupling landing (7, 9, C5; `a57dfd0cf7` merges it) | 12 passed, 24 xfailed |
| `f02ed055cc` | the merge of the monitoring rework (`8453bb5a2c`, A19) | 12 passed, 24 xfailed |
| `a342c8cfac` | the next first-parent merge (origin/main into `ux/walks-round-4`, bringing the floor's F2/F3 through `e286f8248b`) | **5 failed**, 8 passed, 23 xfailed |
| `02bdc617ec` | Floor F2: surprise has one scoring path (parent of the next) | 12 passed, 24 xfailed |
| **`c43fa1ab42`** | **Floor F2: adaptive difficulty has no label signal; the label predicates go** | **5 failed**, 8 passed, 23 xfailed: the tip's figures to the last digit |

On main's first-parent line the first bad commit is `a342c8cfac` (the three commits between it and `f02ed055cc` are
records, references and the UX walk driver); inside the lineage that merge brings, the only commit touching
`adaptive_difficulty`, `sim` or the lock between a good and a bad run is `c43fa1ab42`, and it alone flips the result.
**`c43fa1ab42` is the first bad commit.**

The two named candidates are inert for this gate: the coupling landing (both sides 12/24) and the monitoring rework
(good at its merge). The comment sweep is inert too, shown two ways: (1) an AST comparison of all 55 `Comments: …`
commits between `02bdc617ec` and the tip, each against its first parent, every changed `src/**/*.py` file parsed with
its docstrings removed: 852 files, **0 non-comment changes**, no non-Python file under `src`; (2) the tip's figures
equal `c43fa1ab42`'s to the last printed digit (for example `1.5/0/0`: 0.6053026680823794 / 0.64 at both).

## 3. The cause

`c43fa1ab42` finishes the label retirement past the floor (mvp-0.84): `Bank.__init__` loses `label_signal` (default
`True` until then) and always builds its shared coordinates from `P.alpha_priors()`, the label-free set without
`alpha:z_llm`. The served model has read no label since mvp-0.83 (vaults pass `label_signal=False`), but the
simulations construct `M.Bank(...)` with the default, so until this commit G-AD3-6's truth and filter banks carried
`alpha:z_llm` (48 coordinates; 47 after).

In G-AD3-6 that coordinate is **inert**: the cluster vault's items carry only `z_origin` (`cell_spec`, signals
`{"z_origin": 1.0}`), so the view gives `alpha:z_llm` a zero loading in every projection; its prior is independent of
every other coordinate (zero off-diagonals in `S`), so the filter never moves it and the truth never uses it. What it
did change is **the random stream**. `hyperparameters_learned` draws every seed's truth in one call,
`rng.normal(size=(seeds, truth_bank.d))`, row-major, so with one coordinate fewer every seed's draws shift by one
position per row, and every later draw on the same generator (the answer order, the served points, the logistic
noise, the category draws) is offset by 25. Same model, same seed string, different synthetic learners.

Two experiments at the tip (scratch, untracked; `ad36_probe.py`), each over the thirteen points above:

1. **Restoring `alpha:z_llm`** in the banks (monkeypatching `priors.alpha_priors` to return v1's set): every point's
   `mean_mass` and share equal the last good commit's exactly.
2. **Label-free model and filter, registered stream**: the banks stay label-free; only the truth's first draw takes
   `(seeds, d + 1)` normals and drops the column `alpha:z_llm` held (index 18). Every point again equals the last good
   commit's exactly; a step-by-step comparison at `1.5/0/0` against experiment 1 found identical truth draws on every
   shared coordinate, identical categories at all 300 answers, and filter weights equal to 3e-14.

So the only effect of `c43fa1ab42` on G-AD3-6 is a new realization of the same pre-registered experiment.

**How much a realization matters here.** The same gate at the tip under four other seed strings
(`g-ad3-6-alt1` to `alt4`, every grid point): the pass set's twelve points pass at 8, 8, 10 and 8; 10, 10, 11 and 11
points pass in all, and one to three points outside the pass set pass each time (`0.75/0.25/0`, `0.75/0/0`,
`1.5/0.25/0`, `1.5/0.25/0.5`, `1.5/0.5/0.5`). The gate's verdict (fails, about a third of the grid passing) is stable;
the identity of the points near the 0.80 bound is not. The strict per-point pin records one realization, not a property
of the estimator.

**Intended or regression.** The model change was intended (F2, `refactor-floor-2-design.md` §2.1 and "F2d, AD": the
label-free prior set the only one); its effect on G-AD3-6 was not: the commit message and the design note list what
moved on purpose (the `EPp-repeat.keys` pin, the coupling-off golden, `recovery`'s names) and do not mention this gate,
and F2's gate was the landing gate, which leaves `arc_close` out; F8 (the floor arc's close) is where the arc-close
gate was planned. The estimator, the selection rule, the thresholds and the seed strings are unchanged, and the inert
coordinate made no difference to any figure except through the generator's position. This is a **regression in the
simulation harness's seed stream**, not a change in what AD learns: the truth's realization depended on an incidental
fact (the served bank's coordinate count), so retiring an unrelated coordinate redrew the learners.

## 4. The rest of the arc-close gate

`uv run pytest -n 3 -m arc_close -q` at the tip (67 tests, 13:52 at `-n 3` in a 5 GB scope): **5 failed, 26 passed,
36 xfailed**, 2 warnings. The five failures are the five G-AD3-6 parametrizations of section 1, with the same figures;
**nothing else in the arc-close gate is red**, and no other strict xfail turned into a pass.

## 5. Options

**A. Restore the registered realization in the harness (recommended).** In `hyperparameters_learned`, draw the truth's
normals in the layout the pre-registration ran on: one row per seed of the registered width (the bank's coordinates
plus the retired `alpha:z_llm`'s column at its v1 position), then drop that column. Experiment 2 shows this gives the
registered figures exactly with the label-free model, so `_G_AD3_6_PASS`, the strict xfails and §3.1's record stay
true as written. Add a fail-first guard so the next coordinate change cannot redraw the learners silently: a small
pinned realization (for instance the truth draws' digest, or `hyperparameters_learned` at one point with 2 seeds and 10
answers, pinned to its figures), in the landing gate, so it fails where F2 passed. The ad23 record gets a dated note
under §3.4's results (not an amendment: no registered value changes): the F2 commit shifted G-AD3-6's stream, the
harness restores it, figures unchanged. Ledger row F2-1 closes with the fix commit. This is the honest record because
the cause is a code regression in the harness; the gate itself still fails (24 of 36), as recorded.

**B. Accept the new realization as a recorded amendment.** If the owner prefers the harness to follow the bank's
current shape, the pass set moves to the tip's realization (nine points: the four above leave, `1.5/0.25/0.5` joins)
by a new amendment (A20) made after the results, with this note as its reason; §3.1's figures stand as reported, and
the record says the gate now passes at 9 of 36 points on the new stream. Cost: the pin stays tied to the bank's
coordinate count, so the next retirement or addition of a shared coordinate repeats this.

**C. Re-register the per-point assertion (an owner decision, separately recorded; open, not acted on).** The strict per-point pin is a
25-seed Monte Carlo realization with eight of twelve points within one seed of the bound; under other seed strings 8
to 10 of the twelve pass. A new registration could gate the verdict rather than the identities (for instance the
number of passing points within a range, or more seeds per point so a point's share has a usable margin), or keep the
figures as monitors without a per-point strict marker. The earlier results stand as reported. This is independent of A
and B and is the question the owner would be deciding: whether G-AD3-6's test should pin a realization at all.

**Taken:** A (section 7). **Open for the owner:** C.

**Recommendation (as written before the build):** A now (it restores exactly what was pre-registered and recorded, and the guard closes the class),
and C raised with the owner for the gate's next registration. B only if the owner rejects keeping the v1 column in the
harness.

## 6. What could not be established (at diagnosis)

- Whether other `arc_close` simulations depend on the bank's width the same way and simply happen not to fail: the
  G-AD2 and G-AD3-7/8/11 scenarios draw their truths through `draw_truth`/`cluster_truth`, not through the bank's
  dimension, but their filters' widths changed too, and only their pass/fail was observed (section 4), not their
  figures before and after.
- `refactor-a6.md` records the whole lane on Nov 10 (24 passed, 36 xfailed); no later full arc-close run is recorded
  before this one, so the bisect's good end for the whole lane is that date, and for G-AD3-6 alone the runs in section 2.
- Scratch tooling (untracked): `step.sh`, `ad36_probe.py`, `compare_modes.py`, `ast_proof.py`, `inspect_bank.py` in the
  session's scratchpad.

## 7. Option A, built (2026-12-10, branch `fix/ad3-6-arc-close`)

**The change** (`src/learnloop/sim/ad_synthetic.py`, commit `b7f0685c96`):
- `registered_truth_normals(rng, seeds, names)` draws `seeds` rows of `len(names) + 1` normals and drops the column
  of `REGISTERED_TRUTH_EXTRA` (`alpha:{P.LABEL_SIGNAL}`, the retired label weight). Its position is not a literal: it
  is the coordinate's index in the registered shared order, the feature weights then the signal weights as
  `P.BETA_PRIORS` and `P.ALPHA_PRIORS` list them. A bank that still holds the coordinate, or whose coordinates no
  longer start with that order less it, raises `AssertionError` ("the registered learners cannot be drawn") instead
  of drawing.
- `hyperparameter_truth(point, seeds, seed)` builds the vault, the truth bank and view, and the draws, and returns
  them with the generator positioned after the draws. `hyperparameters_learned` uses it; the rest of the loop is
  unchanged.

**The pin** (`tests/test_ad3_6_registered_truth.py`, landing gate, 0.2 s):
- `test_the_truth_bank_has_the_registered_coordinates_in_order`: the 47 coordinate names at `1.5/0/0`. On failure it
  lists what was added or removed and the first index where the order differs.
- `test_the_first_learners_and_the_next_draw_are_the_registered_ones`: the first two learners at four coordinates
  (`beta:complexity:1`, `alpha:z_panel`, `gamma`, `E:f_C4:retrieval`, to 1e-9) and the generator's next
  `integers(0, 2**30)` (347720213). These values were recorded by running the old draw at `02bdc617ec`, where the
  bank still held the coordinate, so the pin is tied to the registered realization and not to the new code.
- `test_a_bank_that_no_longer_starts_as_registered_is_refused`: a shifted prefix and a bank still holding the retired
  coordinate are both refused.
- **Evidence that it fails without the fix:** with `registered_truth_normals` drawing `len(names)` columns (the
  dropped column removed), the second test fails: every pinned value moves except the first learner's
  `beta:complexity:1`, which sits before the dropped column. With the fix restored: 3 passed.

**Gate and checks on the fixed code:**
- G-AD3-6 (`test_hyperparameters_learned_on_synthetic_vaults`): **12 passed, 24 xfailed**.
- The arc-close lane (`-m arc_close`, `-n 3`, 5 GB scope): **30 passed, 37 xfailed**, 0 failed (67 tests, 14:46); against 5 failed, 26 passed, 36 xfailed before the fix (the four pass-set points pass again, and `1.5/0.25/0.5` is back to its strict xfail).
- The affected landing files (`scripts/affected_tests.py --files` gives `test_ad23_sim.py`, `test_ad23_sim_smoke.py`,
  the new pin, `test_ad_memory_simulation.py`, `test_affected_tests.py`), plus `test_ad3_subject_view.py`, under
  `-m "not arc_close"`: 64 passed.
- `tests/test_identity_pins.py` alone: 376 passed. `ruff check`: clean. `lint-imports --no-cache`: 56 kept, 0
  broken. `check_gate_partition.py`: 37,164 collected = landing 37,097 + arc_close 67.
- Vault notes regenerated after the source commit (`generate_all.py`, `73bcc7d3ca`); the four vault validators pass.

**The other arc-close simulations.** None of them draws at a bank's width:
- I listed every generator call in `sim/ad_synthetic.py`, `sim/ad_memory_experiment.py` and `sim/ad_gates.py` whose
  size is not a plain learner or seed count.
- G-AD2-7/8/14/18, G-AD3-7, G-AD3-8, G-AD3-11 and G-AD3-15 draw their truths through `draw_truth` and
  `cluster_truth`. Those take one named draw per prior (`P.BETA_PRIORS`, `P.ALPHA_PRIORS[2]`, which is `z_origin`,
  unchanged) and per facet or cell, and none of them depends on the bank.
- `fitted_useful_dose` draws over five named coordinates.
- The pools and proposals draw over fixed grids.
- The `rofu`, `ro5`, `ro6`, EVSI-multisim and planted-types sims do not build AD banks.
- So `hyperparameters_learned` was the only width-dependent draw, and nothing else was changed. Their filters' banks
  did lose the coordinate too, but with no item carrying the signal it is never read, and their xfail reasons and
  passes held on both arc-close runs (before and after the fix).

**Open for the owner (option C, not acted on):** whether G-AD3-6's test should keep pinning per point, with strict
markers, one 25-seed realization in which eight of twelve passing points sit within one seed of the 0.80 bound
(under four other seed strings 8 to 10 of the twelve pass). The alternatives are a re-registration, recorded
separately with the earlier results standing: gate the verdict (the number of passing points within a range), use
more seeds per point, or keep the figures as monitors without per-point strict markers.
