# mvp-0.83: adaptive difficulty reads no difficulty label (arc H, H4)

> **To reproduce:** measurement scripts this record runs (among `scripts/difficulty_four_way.py`, `difficulty_receipt_coverage.py`, `label_retirement_counts.py` and `exam_pool_strata_compare.py`) left the tip with the second version floor; check out the git tag `pre-floor-mvp-0.84` to run them.

Branch `refactor/h4-ad-signal`, from D8's tip `a485b6b4a3` (mvp-0.82, migration head 280). The design is
[refactor-h3-h6-design.md](refactor-h3-h6-design.md) §4, §7 and §11 (Q9, Q11). The owner said "Go ahead with H4-H6"
on Dec 3; this branch builds H4 only. Everything here was measured on a synthetic vault; the owner's copies are the
orchestrator's (the procedure is below).

The tag is one constant (`AD_LABEL_SIGNAL_RETIRED_ALGORITHM_VERSION`), its chain entry, its set and predicate
(`ad_label_signal_retired`), one upgrade row (`Link(mvp-0.83, whole_vault_rebuild)`) and one test row. No migration,
no config key, no kill switch, no constant chosen: the label's weight simply leaves the priors, and every other
prior is `ad_priors_v1`'s.

## Every reader of `z_llm` today, and its fate

The design's table (§4) still fits. The readers added since November (the repeat receipts, the grade-time
forecast, the commission re-forecast) all reach the signal through the same two functions, so no new reader needed
its own change.

| Reader | What it did | At and above the tag |
|---|---|---|
| `serve_inputs._z_llm`, through `signal_vector` | the label as a signal, frozen into `item_serve_inputs` at a first serve | Not computed. The row names it `{"value": null, "available": false, "why": "retired"}` |
| `predict.current_spec` (through `signal_vector`) | every live decision's item spec: the serve draw's support, the threshold receipts, the repeat receipts, the grade-time forecast, the commission re-forecast, the report's sensitivity | Reads the retired signal, so no spec carries `z_llm` |
| `repeat_receipts._computed` (through `signal_vector`) | the repeat receipt's inputs record every signal with its availability | Records `z_llm` retired, not read by the prediction |
| `replay._historical_signals` | `z_llm` reconstructed for an attempt with no frozen inputs | Not read |
| `replay._frozen_signals` | every available signal of a frozen row, `z_llm` included | Skips `z_llm`; the row stays as written |
| `priors.ALPHA_PRIORS` (`alpha:z_llm`) in `model.Bank` | the label's weight, a coordinate of every bank | Not a coordinate (`ad_priors_v2` = v1 less this weight) |
| `state.View.projection` | reads each of the view's signals | The views' signals are `z_panel`, `z_origin` (and `z_v1` in the outside arm) |
| `report._identifiability` | contraction of every `β` and `α` coordinate | The `α` coordinates of the bank's own prior set |
| `data_check.data_check` | the label census and the label/correctness correlation | Removed (Q9; every tag: a report, not persisted meaning) |
| `forecasters._features` | the comparator's `b` through the seam; `difficulty_source` in `ItemFeatures` | Untouched: the seam reads no label since H3; `difficulty_source` stays a transported value until H6 |
| `generation.py` (contract text) | the note that `llm_estimate` stays on the item | Untouched (H5) |
| `sim/ad_synthetic.py` | draws synthetic truths from `ALPHA_PRIORS` | Untouched: a simulation's own truth, its banks built with the predecessor's set |
| `scripts/difficulty_four_way.py` | AD's scoring with `z_llm` as served and dropped | Untouched; at the tag both variants read no label and agree |

`z_panel` is untouched (a measurement from the solver panel's rates, not the label).

## What changes at the tag

- **New answers.** A first serve's `item_serve_inputs` row records `z_llm` retired. No live decision, receipt or
  forecast reads the label. The forecasters' version strings name the priors their banks were built from:
  `ad-threshold-v1:ad_priors_v2:ad_hyper_v1`, `ad-threshold-repeat-v1:ad_priors_v2:…`,
  `ad-threshold-grade-v1:ad_priors_v2:…`; so do their `priors` parameter, their `versions`, the threshold
  snapshot's `provenance.prior.version`, the `ad_selections` rows' versions and the `ad_state` rows' versions. The
  category event keeps its name (`ad_category:ad_priors_v1`): the thresholds did not change.
- **History.** AD's state is re-derived by the upgrade's whole-vault rebuild (the existing replayers: `ad_state`,
  `ad_attempt_trace`, `item_forecast_scores`). The replay reads no `z_llm` from any row or item. Serve-input rows
  frozen before the tag stay as written, with the label's value as served. Receipts recorded before the tag keep
  their recorded forecast, and surprise rows go on reading those recorded values (what AD predicted then); nothing
  in surprise filters by forecaster version.
- **Below the tag** the predecessor runs unchanged: the `ReplaySettings` key gains `label_signal` only when it is
  off, the banks keep `alpha:z_llm` and the forecasters say `ad_priors_v1`.
- **State hashes.** AD's state hash covers the bank's coordinate names, so every bank's hash moves at the tag;
  `events_fingerprint` moves for every vault with an LLM-labelled item; selection receipts' state hashes follow.

## Fail-first evidence

`tests/test_ad_label_signal_retired.py` (5 tests) builds the served synthetic vault (`difficulty_replay_helpers`:
two LLM-labelled items, twelve answers) at mvp-0.82 and at mvp-0.83:

- the serve records the signal below the tag and retired at it, the other signals alike;
- below the tag both replay paths carry the signal (frozen rows, and `pi_eig_hard`'s repeat through the historical
  path), the bank has `alpha:z_llm`, and the state hash is `046dccf9…`, the value the base code `a485b6b4a3`
  produced on the same vault (computed by running the base tree's `src` against the same builder; the new code gives
  the same);
- an upgraded copy reads no label, its banks lack the weight, its frozen rows are byte-for-byte as recorded and its
  `ad_state` says `ad_priors_v2`;
- a vault born at the tag replays like an upgraded one.

With the predicate forced to `False` (the gate removed toward the predecessor) three tests fail; forced to `True`
(removed toward the successor) two fail, including the pinned predecessor hash. Both runs were against this branch's
tip with only the predicate changed, then restored.

## The proof on the synthetic vault

The served synthetic vault built at mvp-0.82 outside pytest (the same builder), then the H2 script and the shadow
rebuild on the final code:

| | log loss (n=8) | Brier | first attempt on the LO (n=3) log loss |
|---|---|---|---|
| mvp-0.82, `with_z_llm` (as served) | 0.851900 | 0.317833 | 0.983412 |
| mvp-0.82, `without_z_llm` | 0.824456 | 0.307375 | 0.940186 |
| mvp-0.83 after the upgrade (production replay; both variants agree) | 0.824456 | 0.307375 | 0.940186 |

- Two of the eight scored answers carry `z_llm`; dropping it moves AD's predicted unassisted success by a mean of
  0.0135 (median 0.0070, max 0.0444).
- The tag's production replay reproduces the H2 script's `without_z_llm` arm exactly: an unused weight does not
  move a prediction.
- On the upgraded copy the recorded serve receipts differ from AD replayed to each answer by a mean of 0.0147 (max
  0.0444, 9 receipts): the receipts stand as recorded, and surprise reads them.
- `learnloop upgrade --to mvp-0.83` on a backup-API copy: `ad_state` 4 rows, all `ad_priors_v2`; `ad_attempt_trace`
  20; `item_forecast_scores` 43; the 7 serve-input rows unchanged (2 still hold the label as served); every receipt's
  forecaster version still `ad_priors_v1`; integrity ok, 0 foreign-key violations.
- Shadow rebuild of the mvp-0.82 copy with `--set algorithms.algorithm_version=mvp-0.83`: mastery and facet rows
  differ only in their `algorithm_version` stamp (same values), the schedule not at all; the surprise digest moves
  (the stamp); the live database unchanged. At mvp-0.82 the shadow shows no mastery, facet or schedule change.

## Pins and goldens moved

- **Identity pins** (`tests/goldens/identities.toml`, regenerated with `--write`): `A1-A4.manifest_hash.init`,
  `C3.boundary.init`, `C3.boundary_offer.init`, `C3b.chooser`, `C3b.chooser_offer`, `C3b.start_key`,
  `C3b.start_key_offer`, `C5.init`, `C6.init`. Each hashes the vault's tag (the same nine as at H3). `EPp-repeat.keys`
  keeps its bytes: its fixed input now names the predecessor's priors explicitly.
- **Effective defaults:** the tag line only.
- **`grade_application/history`:** the tag inside the input captures' identities (D8 hashes the tag), the
  forecasters' priors version, AD's coordinates without `alpha:z_llm` and the state hashes; `p_ad`, `p_scored`,
  `b_scored` and the surprise values move in the last place (a bank one coordinate smaller sums in another order;
  no item of that vault carries the label).
- **`diagnosis_journey_golden`:** the tag strings, the forecasters' priors version, the state hashes, the inputs
  hashes. No prediction moved.
- **`placement_stored_misses`:** the tag.
- **CLI surface:** `upgrade --to`'s default only (by hand: its writer also picks up compatible additions already on
  the base, which are not this step's).
- **Chain-tail tests:** 45 files shifted by a script (negative chain indices other than `-1` by one, latest-tag
  equalities, `mvp-0.83` appended to tail tuples and sets).
- **Assertions changed:**
  - `test_epp_repeat_receipts.py`: the repeat receipt records `z_llm` retired and reads only `z_origin`;
  - `test_ad1_outside_and_cli.py`: the data check has no label keys (Q9);
  - `test_te3a_lesson_opportunity.py`: the lazy-coordinate comparison builds its vault at the tag before, so it
    compares lessons only;
  - `test_ad_memory_simulation.py`: the no-mutation check names both prior sets;
  - `test_difficulty_kinds_apart.py`: data_check's audited reads gone; the two `z_llm` readers' descriptions say
    "below the tag only" (their expressions unchanged).

## Q9: the data check

`learnloop ad data-check` no longer reports `difficulty_source` (the label census) or `first_attempt_vs_label`
(Spearman of the first unassisted attempt against the label). The command, its options and its other keys are
unchanged, so `tests/cli_surface.json` needs no change for it. Its JSON loses two keys: an incompatible change of the
report's content, not of the CLI surface.

## The owner-copy procedure (for the orchestrator; read-only on backup-API copies; counts only into tracked files)

Per vault, through the scratch wrapper (`env -i`, scratch `HOME`, `CODEX_HOME`, `LEARNLOOP_CONFIG_DIR`, `TMPDIR`), from
the repository root at this tip. `$BACKUP` is a backup of the vault at `mvp-0.82`; `$WORK` and `$PRIVATE` are outside
every checkout and every live vault. Use one `$AS_OF` for every vault.

```sh
# 0. Two copies of the predecessor (backup API), and the original's hash.
uv run python -c "import sys; from pathlib import Path; from learnloop.db.copies import copy_tree_with_databases as c; \
  [c(Path(sys.argv[1]), Path(d)) for d in sys.argv[2:]]" "$BACKUP" "$WORK/a" "$WORK/b"
sha256sum "$BACKUP"/state.sqlite > "$PRIVATE/original.sha256"

# 1. Copy a (mvp-0.82): AD's scoring with and without z_llm (the script's last three lines), and the shadow rebuild
#    under the successor's tag.
uv run python scripts/difficulty_four_way.py "$WORK/a" --out "$PRIVATE/four_way_a.json" --as-of "$AS_OF"
uv run learnloop rebuild --shadow --json --vault "$WORK/a" --set algorithms.algorithm_version=mvp-0.83 \
  > "$PRIVATE/shadow_a83.json"

# 2. Copy b: the upgrade, the doctor, AD's scoring at the tag, a shadow rebuild twice.
uv run learnloop upgrade --vault "$WORK/b" --to mvp-0.83
uv run learnloop doctor --vault "$WORK/b"
uv run python scripts/difficulty_four_way.py "$WORK/b" --out "$PRIVATE/four_way_b.json" --as-of "$AS_OF"
uv run learnloop rebuild --shadow --json --vault "$WORK/b" > "$PRIVATE/shadow_b1.json"
uv run learnloop rebuild --shadow --json --vault "$WORK/b" > "$PRIVATE/shadow_b2.json"
sha256sum -c "$PRIVATE/original.sha256"
```

**What to report, counts only:**

1. From step 1's stdout: `attempts carrying z_llm`, the `|p shift|` line, and the two `AD scoring` lines (log loss,
   Brier, the first-attempt split).
2. From step 2's stdout: the two `AD scoring` lines must agree with each other and with step 1's `without_z_llm`
   line; `attempts carrying z_llm` must be 0. Also the `receipt p against AD replayed` line (how far the recorded
   receipts sit from AD at the tag; they stand as recorded).
3. From `shadow_a83.json`: `learner_state_diff.summary` (mastery and facet rows should differ only in their
   `algorithm_version` stamp; check one `changes` entry by eye, privately), `schedule` 0, `live_database.unchanged`.
4. On copy b, read-only: `ad_state` rows by `versions_json.priors` (all `ad_priors_v2`), `item_serve_inputs` rows
   whose `z_llm` is available (unchanged from copy a), forecast receipts by `forecaster_version` (unchanged from copy
   a), integrity and foreign-key violations; the doctor's issue counts by code; `shadow_b1` and `shadow_b2` digests
   equal; the original's `sha256sum -c` line.

## The targeted gate

- **Every AD test file** (156 files: `tests/test_ad*`, `test_adaptive*`, `test_difficulty*`, `test_surprise*`,
  `test_epp*`, the shadow and upgrade tests, and every test file naming `adaptive_difficulty`), before the goldens were
  regenerated: 12,701 passed, 14 failed. The failures were the nine tag-hashing pins, the repeat-pin helper's new
  keyword, two chain-tail tests, the repeat receipt's `z_llm` assertion and TE3a's coordinate comparison; each is
  fixed above.
- **The affected set by import** against `a485b6b4a3` (`scripts/affected_tests.py`: 1,557 files), sixteen chunks at
  `-n 4` with `-m "not arc_close"`: 33,240 passed, 4 failed, 117 skipped, 7 xfailed. The four: three chain-tail pins
  the script had missed and `head_vault_at_latest` (it set the latest tag's predecessor directly, which is now the
  capture tag, so the capture activation never froze the fixture's history and a later rebuild refused). All fixed in
  `23999e6842`.
- **After the fixes:** the four files, every file touched after the first run and every user of the helper (21
  files): 1,582 passed, 3 skipped, 1 xfailed. The pins, retired-config identities, architecture, test layout,
  effective defaults, CLI surface, structure ratchets, the shadow-rebuild and rebuild-equivalence tests, the replay
  ledger guard, the three regenerated goldens and the four-way script's tests: 188 passed.
- `ruff check` clean; `lint-imports --no-cache` 56 kept, 0 broken; the two gates collect every test once (36,775:
  landing 36,709, arc close 66); the vault validators after the references' regeneration (below the record's commit).
- The structure ratchet passes with no number raised; its `--write` would also lower numbers that moved on the base
  before this branch, so it was not run into the golden.

## Not verified

- The owner's vaults (the procedure above is the orchestrator's).
- The whole landing gate, the arc-close gate and the durability lane. The targeted gate is in the status row.
- A live serve at the tag through the desktop or the phone (the serve hook is exercised by the synthetic builder and
  the AD tests).

## Open

- **`adaptive_difficulty.priors`** (config, `Literal["ad_priors_v1"]`) is declared and read by nothing; from this tag
  it names the predecessor's prior set. Ledger H4-1, with H6's config removals.
- **The AD memory spec** (`docs/specs/spec_ad_memory_v1.md`, ADM2a) plans its own priors as `ad_priors_v2`; this tag
  took that name, so ADM2a's priors become `ad_priors_v3` (a note for the spec's owner, not changed here).
