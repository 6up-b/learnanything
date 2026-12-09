# The second floor: moving `OLDEST_SUPPORTED` past mvp-0.71, a design note

Owner decision, 2026-12-07: "im fine with moving the version floor past mvp 0.71". This note designs the move and
the removals it allows, chiefly what is left of the retired difficulty label (arc H; design
[refactor-h3-h6-design.md](refactor-h3-h6-design.md) §6, Q8, Q10; records [algorithm-mvp-0.71.md](algorithm-mvp-0.71.md),
[algorithm-mvp-0.83.md](algorithm-mvp-0.83.md), [algorithm-mvp-0.84.md](algorithm-mvp-0.84.md), [refactor-h6.md](refactor-h6.md)).

**Status (2026-12-07).** The owner answered §6: floor mvp-0.84, delete the three H2/H3 measurement scripts, remove
`mastery.irt.difficulty_from_prior`, retire the three switches after the vault report, H3-R11 by option (a) with the
`+difficulty` arm retired under its own tag after this arc; "move the floor up". F0 and F1 landed (origin/main
`46e156e8cc`, route tag `pre-floor-mvp-0.84`; §8 records F1). F2 and most of F3 are built (2026-12-08, §9); the capture
activation stays for now by decision (a later step, §9), and F4 waits on the owner. The counts below were taken at mvp-0.86 and corrected where mvp-0.87 (open
lessons, merged before F1) changes them.

**As written, nothing here was built** (§8 and §9 record what was built since). No source change, no tag, no migration. Base: `034fb46dc7` (origin/main, mvp-0.86,
migration head 281); line numbers are at that commit. No test was run, no vault or copy was opened, no model was
called. Line counts are measured where a whole function or file goes and estimated (marked ~) where a branch goes;
each step's record gives the exact numbers.

## 0. The short version

- **Recommended floor: `mvp-0.84`** (`EXAM_STRATA_RETIRED_ALGORITHM_VERSION`). It is the lowest tag at which every
  version-gated reader of the label is unreachable: mastery's seam and the EB path (gated at mvp-0.71), AD's `z_llm`
  (mvp-0.83) and the exam pool's strata (mvp-0.84). A floor at mvp-0.71 leaves the AD and exam halves for a third
  move; a floor at the head (mvp-0.87; mvp-0.86 when written) buys a few small gates and empties the upgrade table (§1.2).
- **New git tag: `pre-floor-mvp-0.84`**, annotated, on the origin/main commit just before the floor-move landing
  (that landing's first parent): the last code whose upgrade table runs from mvp-0.58. `pre-floor` stays where it is
  and keeps its meaning (below mvp-0.58). The orchestrator places and pushes it (§1.3).
- **No new algorithm tag, no migration.** Nothing changes for a vault at or above the floor, by construction. The
  owner's vaults change only by their own upgrade to mvp-0.84 with today's code, which runs the already-designed
  successors (§3).
- **What could go**, at floor mvp-0.84: 26 of the table's 29 upgrade rows (28 at mvp-0.86) and the six legacy-reconstruction
  activations behind them (~265 lines of `ops/upgrades.py`, all 537 of `db/stores/legacy_captures.py`, ~80 more in
  stores and hooks); the label's remaining code (~480 src lines, plus 1,317 lines of three H2/H3 measurement
  scripts if the owner retires them); and ~105 other gate sites for mvp-0.58 to mvp-0.84 with their predecessor
  branches (~1,000 to 1,400 src lines, estimated). Tests: 63 test files pin a vault below mvp-0.84 on purpose and 155
  name a tag in [mvp-0.58, mvp-0.84) at all; roughly 3,000 to 4,500 test lines go (§2.6).
- **Owner first:** every live vault upgraded to mvp-0.84 or later with today's code, on copies first; then
  `scripts/vault_report.py` shows it (§3). The floor-move landing waits for that output.
- **Ledger:** H6-1 and H3-R11 are not decided by the floor (their reads are not tag-gated; options in §4); H6-2
  recurs with every config retirement here and should be settled first; H-6 is unaffected.

## 1. How the first floor was set, and what moving it requires

### 1.1 The first floor (ADR-019)

`algorithm_versions.OLDEST_SUPPORTED` (`src/learnloop/algorithm_versions.py:1239`) is the floor, `mvp-0.58`
(`FIGURE_WAIT_ALGORITHM_VERSION`), set on 2026-11-12 when the owner had upgraded the live vaults to it (refactor D1,
[refactor-d1.md](refactor-d1.md); ADR-019, `docs/learnloop-architecture-vault/Decisions/ADR-019 The oldest supported tag.md`).

- **Refusal.** `src/learnloop/version_floor.py` raises `BelowOldestSupported` (`:133`) at every door: `load_vault`,
  `doctor` before `--fix-state`, the MCP server's and phone host's attach (their `SchemaMismatch`, exit 78), the
  desktop's `initialize` (error code `vault_below_oldest_supported`), an unfinished journal from below the floor
  (`refuse_journal_below_floor`, `:218`), and a forced shadow rebuild. A keyless config is refused the same way; an
  unknown tag raises `UnknownAlgorithmVersion` (`:173`).
- **The route.** `upgrade_commands` (`:103`) is the one place that names it: `git worktree add ../learnloop-pre-floor
  pre-floor`, the `--to mvp-0.7/0.8/0.9` steps for a vault older than the chain (`_PRE_CHAIN_STEPS`, `:61`), then
  `uv run --directory ../learnloop-pre-floor learnloop upgrade --vault <path>`, then open the vault here. The
  mvp-0.12 same-cause guard caveat (`_GUARD_ROUTE`, `:125`) is appended when a route crosses that link.
- **The tag.** `pre-floor` is annotated, on `5231b1bf1b` (2026-11-13): "the last commit with the vault upgrade chain
  (mvp-0.6 to mvp-0.59)". Its own `learnloop upgrade` takes any vault to mvp-0.59, which opens here.
- **The table.** Refactor D3 replaced the per-link modules with `ops/upgrades.UPGRADES` (`src/learnloop/ops/upgrades.py:317`),
  one `Link(tag, activate)` per successor from the floor up; ADR-019: "When the floor rises, the rows at or below it go
  with the gates and kill switches, so the table always starts at the floor."
- **Tests.** `tests/test_version_floor.py` (each door, the message's parts, the route, the journal, the shadow
  rebuild, nothing in `src/` calling the allowance); `tests/test_upgrades.py` (every row's kept properties). A test
  that builds an old vault on purpose goes through `tests/helpers.py`'s `allow_below_floor` (`:545`), which
  `set_algorithm_version` (`:467`) and `pin_old_basic_vault` (`:480`) call.
- **The standing rule** (strategy v3 §2.18 L7, in ADR-019): when the owner's `scripts/vault_report.py` shows every
  live vault at or past a tag, one chore step raises the floor to it and removes the gates and kill switches at or
  below it; a retired switch's field goes into `config/retired.py`'s `RETIRED_FIELDS`.

### 1.2 Which tag

What each candidate floor makes unreachable, beyond today's:

| Floor | Gates that die (tags) | The label | Upgrade rows left | Cost to the owner |
|---|---|---|---|---|
| `mvp-0.71` (`LABEL_RETIRED`) | mvp-0.59 to mvp-0.71: 13 tags, ~75 gate sites | mastery's seam branch, the EB path, the label config, the kill switch `mastery.irt.difficulty_from_prior`, the recorded-curve branch. **Not** AD's `z_llm` (mvp-0.83) or the exam strata (mvp-0.84) | 16 (mvp-0.72 to mvp-0.87) | upgrade to ≥ mvp-0.71 |
| **`mvp-0.84`** (`EXAM_STRATA_RETIRED`) | mvp-0.59 to mvp-0.84: 26 tags, ~125 gate sites | all of the above, plus AD's `z_llm` at serve, in replay and in its priors, and the exam pool's stratum (the last version-gated reader of `item.difficulty`, `goals/exam_pool.py:50`) | 3 (mvp-0.85, a whole-vault rebuild; mvp-0.86 and mvp-0.87, projections) | upgrade to ≥ mvp-0.84 |
| `mvp-0.87` (head; `mvp-0.86` when written) | plus own-disclosure (3 sites), reveal verdicts (5 sites) and open lessons (mvp-0.87) | nothing more | 0: the table is empty until the next successor, so `tests/test_upgrades.py` has no row to run and the journal-from-the-floor test (`tests/test_version_floor.py:334`) has nothing to complete | upgrade to the head, which turns on reveal adjudication (mvp-0.86, a few days old), whose job sends shown tutor replies to the Decider |

Why mvp-0.84 and not the head: it reaches every label gate, keeps one row of each activation kind in the table (so
the upgrade machinery stays tested by real rows), and does not make adopting the newest successor a precondition.
Between mvp-0.71 and mvp-0.84 the difference is the AD and exam halves of the label plus mvp-0.72 to mvp-0.82's
predecessor paths, among them the six upgrade activations that reconstruct legacy history (§2.3), which are the
largest single block. The owner's "past mvp 0.71" reads as strictly above it; mvp-0.84 is.

`OLDEST_SUPPORTED` becomes `EXAM_STRATA_RETIRED_ALGORITHM_VERSION` (one line, `algorithm_versions.py:1239`).
`SUCCESSOR_CHAIN` keeps every tag: stored rows name old tags, and `successors_from` indexes the chain.

### 1.3 The new git tag and the route

**Name: `pre-floor-mvp-0.84`.** It says what it is for and which floor it serves, and later floors follow the pattern
(`pre-floor-mvp-0.NN`). `pre-floor` is never moved or renamed: the code at `pre-floor-mvp-0.84` names it in its own
refusal for a vault below mvp-0.58.

**Placement (the orchestrator, not an implementer):** on the floor-move landing's first parent, i.e. the origin/main
tip the landing is built on, tagged and pushed in the same session as the landing push, so the route the new refusal
names exists from the moment the refusal can be seen:

```
git tag -a pre-floor-mvp-0.84 <origin/main tip before the floor move> -m "The last commit whose upgrade table runs from mvp-0.58.

From the next commit the code opens and upgrades vaults from mvp-0.84 (ADR-019). To bring an older vault there:
  git worktree add ../learnloop-pre-floor-mvp-0.84 pre-floor-mvp-0.84
  uv run --directory ../learnloop-pre-floor-mvp-0.84 learnloop upgrade --vault <vault>
(a vault below mvp-0.58 first takes the pre-floor route its refusal names), then open it on the current code."
git push origin pre-floor-mvp-0.84
```

That commit's `learnloop upgrade` takes a vault at mvp-0.58 to mvp-0.83 to its head (mvp-0.87 at main when F1 was built),
which is at or above the new floor.

**The route becomes two hops.** `version_floor.upgrade_commands` gets a table of hops instead of one constant:

| A vault at | Commands |
|---|---|
| mvp-0.58 to mvp-0.83 | `git worktree add ../learnloop-pre-floor-mvp-0.84 pre-floor-mvp-0.84`, then `uv run --directory ../learnloop-pre-floor-mvp-0.84 learnloop upgrade --vault <path>` |
| below mvp-0.58, or no tag | the `pre-floor` hop exactly as today (with its `--to` steps below mvp-0.9 and the mvp-0.12 guard caveat), then the `pre-floor-mvp-0.84` hop |

`PRE_FLOOR_TAG` becomes an ordered tuple of `(floor at that tag, git tag, worktree)`; `BelowOldestSupported._message`
joins the hops; the guard caveat stays tied to the first hop (it reads `_GUARDED_TAG`, mvp-0.12). The refusal a vault
at mvp-0.80 would show, for `<path>`:

> `<path>` is at mvp-0.80, older than mvp-0.84, the oldest version this LearnLoop opens. This LearnLoop has no upgrade
> below mvp-0.84; the code tagged pre-floor-mvp-0.84 has it. In your LearnLoop checkout, run `git worktree add
> ../learnloop-pre-floor-mvp-0.84 pre-floor-mvp-0.84`, then `uv run --directory ../learnloop-pre-floor-mvp-0.84
> learnloop upgrade --vault <path>`; then open the vault here.

A vault at mvp-0.54 shows the `pre-floor` hop's two commands first, then the two above. The desktop's error code
stays `vault_below_oldest_supported`. Other text that names `pre-floor` alone moves to the same helper:
`cli/app.py:111`, `:121`, `:129`, `:134`; `activation_journal.py:28`; `ops/upgrades.py:7`, `:422`.

### 1.4 Upgrade-table rows that go

The 26 rows `Link(mvp-0.59)` to `Link(mvp-0.84)` (`ops/upgrades.py:319-398`) go with their imports (`:34-62`) and the legacy helpers' imports (`:66-77`). The three
left, `Link(OWN_DISCLOSURE, whole_vault_rebuild)`, `Link(REVEAL_VERDICT, idempotent_projection)` and (since mvp-0.87)
`Link(OPEN_LESSONS, idempotent_projection)`, keep one activation of each common kind; the first row's predecessor is then the floor, as ADR-019 requires. The activations
used only by removed rows go with them (§2.3): `legacy_order_then_rebuild` (mvp-0.65),
`legacy_lifecycle_inputs_then_rebuild` (mvp-0.66), `legacy_mastery_seeds_then_rebuild` (mvp-0.67),
`frozen_grade_curves_then_rebuild` (mvp-0.72), `revised_probe_beliefs_then_rebuild` (mvp-0.79),
`legacy_diagnosis_inputs_then_projection` (mvp-0.82). `Activation.snapshot` loses its only user
(`_freeze_grade_curves`); whether the hook stays as machinery is the step's call.

### 1.5 Tests and fixtures that name tags below the new floor

Counted at the base over tracked `tests/*.py` (literal `mvp-0.NN` or a tag constant or its `*_VERSIONS` set):

| Tag | Files | Tag | Files | Tag | Files |
|---|---|---|---|---|---|
| mvp-0.58 | 20 | mvp-0.67 | 14 | mvp-0.76 | 22 |
| mvp-0.59 | 24 | mvp-0.68 | 16 | mvp-0.77 | 20 |
| mvp-0.60 | 15 | mvp-0.69 | 16 | mvp-0.78 | 21 |
| mvp-0.61 | 18 | mvp-0.70 | 38 | mvp-0.79 | 30 |
| mvp-0.62 | 18 | mvp-0.71 | 26 | mvp-0.80 | 22 |
| mvp-0.63 | 14 | mvp-0.72 | 26 | mvp-0.81 | 26 |
| mvp-0.64 | 14 | mvp-0.73 | 20 | mvp-0.82 | 30 |
| mvp-0.65 | 17 | mvp-0.74 | 21 | mvp-0.83 | 18 |
| mvp-0.66 | 15 | mvp-0.75 | 23 | | |

Union over [mvp-0.58, mvp-0.84): **155 files** (87 for [mvp-0.58, mvp-0.71); 162 for [mvp-0.58, mvp-0.86)). Of these,
**63 pin a vault to such a tag** on purpose (`set_algorithm_version`, an `algorithm_version =` write, a
`BEFORE`/`PREDECESSOR` constant); the rest name a tag as a stored row's value, a constant asserted, or a chain
walk. *Corrected by F1 (§8):* the floor move does break some of them. `set_algorithm_version` registers the
allowance, so a test vault below the floor still opens, but a test that upgrades across a removed row finds no row,
and a copy of a module-scoped vault made in a later test is outside that test's allowance; F1 gives those tests the
rows back (`tests/below_floor_upgrades.py`) and registers the copies. They break, one family at a time, as each gate's predecessor branch is deleted. Their
fate, by kind:

- **Predecessor tests** (the vault pinned below the tag to show the old path, e.g. `tests/test_irt_difficulty.py`'s
  `BEFORE = PROBE_ROUTER_ALGORITHM_VERSION`, `:41`): **deleted** with the branch they test.
- **At-the-tag tests** pinned to a tag below the new floor (e.g. a test at `NOT_RIGHT_NOW_ALGORITHM_VERSION`):
  **moved** to the head (drop the pin) in the step that removes that tag's gate; the assertion stays.
- **Upgrade tests** that upgrade from a tag below the floor (e.g. `tests/test_ad_label_signal_retired.py`'s
  born-at-tag against upgraded comparison, `tests/test_capture_tag_activation.py`): **deleted** with the row.
- **Row-tag tests** (a stored row named mvp-0.65, a facet state recorded at mvp-0.59): **kept**.
- **Chain and table tests** (`test_algorithm_versions`, `test_upgrades`, `test_version_floor`, `test_kill_switches`,
  `test_effective_defaults_golden`): **edited** in the floor-move step.

The two tracked fixtures do not move. `fixtures/migration_head/learnloop.toml:7` records `mvp-0.6` and
`fixtures/mvp017_route_check_replay/learnloop.toml:7` records `mvp-0.17`: both were already below the first floor,
are opened only through the allowance and are kept for their row shapes (ADR-012 as amended: row readers stay). The
migration-head fixture's recorded version and README need no change, since there is no migration. Their tests
(82 files read `MIGRATION_HEAD_FIXTURE`; `test_mvp017_route_check_replay.py`, `test_route_rules_in_grader.py:935`,
`test_lp_claim_fixes.py:366`) read rows, migrations and a recorded replay, not a predecessor path; any that runs a
vault-tag gate on them is found by the step that deletes it.

### 1.6 Identity pins and goldens

| Pin or golden | Moves? | Why, and what to do |
|---|---|---|
| `tests/goldens/identities.toml`, `init` arms | **no** | Every gate deleted is already true at the head, and `identity_dump` puts retired fields back. Two constants must be kept where code becomes unconditional: the placement predictor's `{"item_term": "none"}` (`placement/predictor.py:67-72`) and AD's `ReplaySettings.key()` entries `"kl_measure": true` and `"label_signal": false` (`adaptive_difficulty/replay.py:123-131`). |
| `identities.toml`, `legacy` arms (33 entries, a tagless config) | **some** | A tagless config takes every predecessor branch today (`label_retired(None)` is false). `C1.legacy` (and `C2.mastery_ekf.legacy` if it is the same predictor) hashes without `item_term`; it moves when the branch goes. The tagless config is refused at every door since D1 (the reason `OBJECTIVE_CONFIGS` already omits it, `tests/identity_pins_helpers.py:160`). Recommendation: drop the `legacy` arm of each pin whose value reaches a deleted gate, recorded in the step's note (Q6). |
| `tests/goldens/identity_shapes.toml` | **yes, deliberately** | `MasteryConfig` (`:150`) and `MasteryIRTConfig` (`:165`) list the eight label fields; retiring them turns each into a `retired ...` line (the shape generator reads `RETIRED_FIELDS`, `identity_pins_helpers.py:2191`). The hashes do not move; the shape records it. Regenerate in that commit (`python tests/test_identity_pins.py --write`) with the reason. This is the pin that kept `mastery.claim_fixes_enabled` (`tests/test_kill_switches.py:113`); here the owner's Q10 is the decision. |
| `tests/goldens/effective_defaults.toml` | **yes** | Eight `mastery.irt.*` lines (`:653-661`) and the retired switches' lines (`:485`, `:518`, `:772`) leave. Plain config, not an identity (as in H6). |
| `tests/fixtures/diagnosis_journey_golden.json` | **yes** | (1) `decision_state.versions.config` moves again on every config retirement (H6-2, §4). (2) Cases pinned below the floor run predecessor code: `fg1_ask_now`, `fg1_wait`, `fg1_refused_before_authoring`, `causal_reread_and_request` record rows at mvp-0.69 (the probe router's predecessor); `budget_stop`, `value_stop` at mvp-0.21; `text_prerequisite` at mvp-0.16. When a gate they cross goes, they take the head path under an old label and their output changes. Port each case to the head in the step that changes it, regenerate that case with its reason, or delete it if its subject was the predecessor. |
| `tests/goldens/mastery_seed_replay.json` | **yes, in the mvp-0.67 step** | `tests/test_mastery_seed_replay.py` replays at mvp-0.66 to mvp-0.74; the arms below the floor go. |
| `due_queue/*`, `grade_application/*`, `placement_stored_misses.json`, `post_miss_choice.json` | no | Built at the head (`LATEST_ALGORITHM_VERSION`) or with no tag pin. |
| `tests/goldens/structure.toml` | numbers fall | The structure ratchets name stage artifacts and count functions; lower them by hand in each step (never `--write`). |
| `tests/cli_surface.json` | no | `upgrade --to` defaults to the head; nothing else names a tag. |
| C2, C2p (field comparator), A9, A19 (whole item dumps) | no | The label's model fields stay (§2.1) and the field comparator is H3-R11's (§4). |

## 2. Inventory: code reachable only below the candidate floor

Method: an AST scan of `src/` and `scripts/` for every call of a tag predicate and every `in`/`not in` test of a
`*_VERSIONS` set (125 gate sites for tags mvp-0.58 to mvp-0.84, 133 to the head), each sized by the branch that runs
only below the tag, then reading the callee where the branch is a one-line `return predecessor(...)`; plus `git grep`
for the label's fields, the EB names and the upgrade-only helpers. **Row-tag readers stay:** a test of a stored row's
tag (`facet_state.algorithm_version`, a decision's tag, `attempt_applied_at_version`) is history, not the vault's tag.

Two reachability traps the scan cannot settle and each step must check by hand:

- **No vault, or a bare config.** Several predicates read `getattr(config, "algorithms", None)` and answer False for
  a caller without a vault: `ai/input_capture.enabled` ("a caller with no vault ... keeps the predecessor's paths",
  `:20`), `diagnosis/causal_orchestrator.py:885` (`routed = vault is not None and probe_router_on(...)`),
  `scheduling/serving_exclusions.py:143`, `:169` (`getattr(vault, "config", None)`),
  `daily_plan/adherence/ignition.py:227` (`True if config is None`), `objective_chooser.py:248`. Deleting the
  predecessor gives those callers the head path. Each such caller (tests, sims, harnesses, a reader handed a bare
  config) is listed in its step, with the decision.
- **Harnesses pinned below the floor.** `curriculum/golden_path_fixture.py` (mvp-0.8) and
  `learner/recall_calibration.py` (mvp-0.6) build scratch vaults there (ledger D-24, still queued); as gates go they
  compute the head's path under an old label. Unchanged in kind by this arc; noted per step.

### 2.1 The label (floor ≥ mvp-0.84 for all of it; mastery's part at ≥ mvp-0.71)

| Site | Below the floor | Fate | Lines |
|---|---|---|---|
| `learner/mastery.py:834-864` `item_irt_params` | the label branch: `difficulty_from_prior`, item → LO prior → `difficulty_default`, `difficulty_prior_scale`, clamp (`:856-864`) | **delete**; the function returns `(irt.discrimination_default, 0.0)` | ~22 |
| `learner/mastery.py:867-887` `resolve_item_irt_params` | the EB posterior's `b_mean` (`:885-887`) | **delete** the function; its 12 callers call the label-free seam (Q9) | 21 |
| `learner/mastery.py:890-937` `update_item_difficulty` | the EB step | **delete** | 48 |
| `attempts/attempts.py:4149-4153` | `item_parameter_state` loaded into the prior state | **delete** the field and its read | ~6 |
| `attempts/attempts.py:4755-4769` | the `else` that applies a recorded curve (dead once `label_retired` is always true) | **delete** | ~4 |
| `attempts/attempts.py:5051-5072` | the EB update in `_belief_update`; `BeliefUpdate.next_item_parameters` and its persistence (`:5105`; `db/stores/attempts.py:1374`, `:1411-1412`) | **delete** | ~30 |
| `db/records.py:102` `ItemParameterState`; `db/repositories.py:1159`, `:1206`, `:1294-1295`; `db/stores/practice_state.py:593-611` | the EB state's model, reads and upsert | **delete**; the table stays (DERIVED, `db/table_roles.py:404`; its replayer clears it, `substrate/rebuild_orchestrator.py:150`; AD's guard lists keep naming it, `adaptive_difficulty/column_classes.py:367`, `protected_tables.py:142`, `:689`) until arc J drops it | ~45 |
| `delayed_checks.py:112`, `placement/predictor.py:59-60` | the EB reads | **delete** | ~5 |
| `placement/predictor.py:67-72` | `item_term` conditional in the version hash | **keep the constant** `{"item_term": "none"}` (C1) | 0 |
| `learner/calibration.py:66` | the predecessor's miscalibration reading | **delete** the branch | ~10 |
| `adaptive_difficulty/surprise_forecast.py:67`, `:232` | no AD forecast below mvp-0.71 | **delete** the early returns | 4 |
| `attempts/surprise.py:66-202` `compute_surprise` | `record_source=False` and `direct=False` paths (mvp-0.71, mvp-0.73) and the unclipped centre (mvp-0.76, `:138`) | **delete**; the parameters go | ~25 |
| `adaptive_difficulty/successor.py:95-101` `label_signal_read`; `replay.py:119-156` (`ReplaySettings.label_signal`, `kl_measure` from the tag) | the label as a signal | **delete** the predicate and both fields; `key()` keeps emitting `"label_signal": false, "kl_measure": true` | ~20 |
| `adaptive_difficulty/replay.py:274-280` `_historical_signals` | `z_llm` rebuilt from a historical item's label | **delete** the label branch | ~5 |
| `adaptive_difficulty/replay.py:283-291` `_frozen_signals` | skips a frozen `z_llm` | **keep, unconditional**: rows frozen below mvp-0.83 still hold `z_llm` (a row reader) | 0 |
| `adaptive_difficulty/serve_inputs.py:125-133` `_z_llm` | reads the label at serve | **delete** the label branch; keep the writer of the "retired" unavailable row (its bytes are frozen) | ~6 |
| `adaptive_difficulty/priors.py:138`, `:143-165`, `:330` | `alpha:z_llm`, `base_signals`, `alpha_priors`, `priors_version`, `versions` by `label_signal` | **delete** the parameter; the label-free set is the only one. Keep the name `ad_priors_v1` (`snapshot_parts.py:84` names events by it; stored receipts name both) | ~20 |
| `adaptive_difficulty/model.py:241`, `:264`; `predict.py:154-159`; `serve.py:53`, `:119`; `repeat_receipts.py:265-389`; `report.py:183` | `label_signal` plumbing | **delete** the parameter | ~15 |
| `goals/exam_pool.py:46-60` (`_DIFFICULTY_STRATA`, `_difficulty_stratum`), `:178`, `:404-463`, `:556-602` | the stratum tie-break, the last version-gated reader of `item.difficulty` | **delete**; keep reading stored rows' `difficulty_stratum` (`:198-204`) | ~30 |
| `config/schema.py` `MasteryIRTConfig`: `difficulty_from_prior`, `difficulty_prior_scale`, `difficulty_default`, `eb_difficulty_enabled`, `b_prior_variance`, `b_learning_rate_scale`, `b_max_step`, `b_var_min` | read only by the deleted branches (and the H2 scripts) | **into `RETIRED_FIELDS`** with their defaults, as H6 did for its five | −40, +8 |
| `config/kill_switches.py:143` `mastery.irt.difficulty_from_prior` (UNTAGGED) | its off value is H3's path | **delete** the row (Q7: an untagged switch needs the owner by name; Q10 covered it) | 1 |
| `params/parameter_registry.py:2558`, `:2800-2806` | registry rules naming the EB fields | **delete** (the registry manifest is not a compared identity) | ~8 |
| `sim/ad_memory_experiment.py:50`, `:56`; `sim/ad_synthetic.py:279`, `:319` | read `config.irt.difficulty_default` (0.0) as "no item term" | **replace** with `0.0`: same numbers | 0 |
| `scripts/difficulty_four_way.py` (869), `scripts/difficulty_receipt_coverage.py` (265), `scripts/label_retirement_counts.py` (183) | H2/H3 measurement: arms that switch the label on and off and replay at the predecessor; at the floor arm (a) is already label-free and the shadow rebuild refuses the predecessor | **delete**, with `tests/test_difficulty_four_way.py`, `test_difficulty_receipt_arms.py`, `test_difficulty_receipt_coverage.py`, `test_label_retirement_counts.py`, `difficulty_replay_helpers.py` (Q5). Check `scripts/offline_policy_readiness.py` and `scripts/reveal_adjudication_stored.py`, which import one of them, first | 1,317 |

**Stays, and why:**

- `PracticeItem.difficulty`, `.difficulty_source`, `LearningObject.difficulty_prior`, `.difficulty_source` (model
  fields): `vault/hashes.py` `practice_item_hash` hashes the stored value as written (the frozen hash input pinned by
  `tests/test_label_writers_stopped.py`); A9 and A19 dump whole items; old YAML must load; and the field comparator
  reads them (next item).
- The field comparator's label inputs: `field/outcomes.py:615-662` (`difficulty_source`, the `decision_features.difficulty_b`
  override, the `_missing_historical_prior` flag, `difficulty_variance`), `adaptive_difficulty/forecasters.py:72-91`,
  `field/success_head.py` and its coverage, `field/probability_states.item_view`. **Not tag-gated**: H3-R11 and H6-1
  (§4) decide them.
- `adaptive_difficulty/serve_inputs._z_panel`'s `difficulty_source` read (H6 kept `not_solver_panel` bytes for an
  item whose marker names another source) and `followup_run/admission.SYSTEM_AXES` `"difficulty"` (hashed into the
  manipulation audit): not gated, frozen by design.
- `vault/writer.py` key order, `db/stores/pf.py` `_CANDIDATE_COLUMNS`, `content/proposals/patches.py` `_LABEL_KEYS`:
  transport while the fields and column exist.
- The `item_parameter_state` table and `pf_candidates.difficulty`: arc J's drop list, owner approval.
- `tests/test_difficulty_kinds_apart.py`: its table loses the deleted sites; the guard stays.

Label total: ~480 src lines (measured functions plus estimated branches), 1,317 script lines, and in tests roughly
the 1,454 lines of the H2/H3 measurement tests and helpers plus the predecessor halves of `test_irt_difficulty.py`
(411; six `BEFORE` uses), `test_irt_end_to_end.py` (190), `test_item_parameters.py` (186, EB), `test_calibration.py`,
`test_surprise_reads_ad_forecast.py`, `test_ad_label_signal_retired.py` and `test_exam_pool_strata_retired.py`.

### 2.2 The floor's own code

| Site | Fate | Lines |
|---|---|---|
| `algorithm_versions.py:1239` | `OLDEST_SUPPORTED = EXAM_STRATA_RETIRED_ALGORITHM_VERSION` | 1 |
| `algorithm_versions.py:1179-1513` (sets and predicates for mvp-0.59 to mvp-0.84) | **delete** each vault-tag set and predicate with its last caller; **keep** a set a row-tag reader uses (`FACET_BELIEF_FIX_VERSIONS`, `PROBE_ROUTER_VERSIONS`, `LIFECYCLE_INPUTS_VERSIONS`, and any other §2.4 marks "row") and every tag constant (stored rows and records name them) | ~250 |
| `version_floor.py:52-130` | the hop table and the two-hop message (§1.3); `RECURRENCE_GROUP_ALGORITHM_VERSION` stays for the guard caveat | ~+25 |
| `config/retired.py` docstring | the exception "except a predecessor tag's rule below the tag that retired the field" and `retired_value` (`:202`) lose their last users (`diagnosis/probe_episodes.py:1081`, `diagnosis/voi_forecasting.py:153`, both mvp-0.77 predecessors): **delete** | ~15 |

### 2.3 Upgrade-only code (floor ≥ mvp-0.82 for all of it)

| Site | Used by | Fate | Lines |
|---|---|---|---|
| `ops/upgrades.py:149-303` activations and helpers; `:319-398` rows; `:34-62`, `:66-77` imports | rows mvp-0.59 to mvp-0.84 | **delete** | ~265 of 773 |
| `db/stores/legacy_captures.py` (the whole file: `_Certifier` 239 lines, `reconstruct_legacy` 56, helpers) | `_legacy_inputs_then_project` only | **delete**; keep every reader of the captures it wrote (`incomplete`, `legacy_reconstructed`) | 537 |
| `db/stores/attempts.py:205-220` `rank_legacy_attempts`, `:236-243` `record_legacy_lifecycle_inputs`; `db/stores/practice_state.py:45-53` `record_legacy_mastery_seeds`; `db/stores/grade_curves.py:97-120` `snapshot_grade_curves` | the mvp-0.65/0.66/0.67/0.72 activations | **delete**; the rows they wrote stay and are read as recorded | 57 |
| `attempts/lifecycle_inputs.py:45-54` `reconstructing_legacy_lifecycle_inputs`, `learner/mastery_seed.py:44-53` `reconstructing_legacy_mastery_seeds`, and the hooks they set in replay | the observation-only passes | **delete** | ~30 |
| `substrate/rebuild_orchestrator.py:780` | the predecessor rebuild the capture activation ran (raw provenance below mvp-0.82) | **delete** the branch | ~10 |
| `attempts/attempts.py` `reproject_revised_probe_beliefs` | also `attempts/regrade.py`, `cli/grading.py` | **keep** | 0 |

Tests that go with them: `tests/test_legacy_capture_certification.py` (458), the legacy halves of
`test_capture_tag_activation.py` (275), `test_input_capture_store.py` (259), `test_attempt_order.py` (157) and
`test_teacher_te5_grade_curves.py` (308), and the rows' cases in `test_upgrades.py` (parametrized over `UPGRADES`, so
most shrink by themselves).

### 2.4 Other gates, by tag

"Row" marks a reader of a stored row's tag: kept. Sizes are the below-tag branch at the site; "+callee" marks a
predecessor function or SQL twin that loses its last caller.

| Tag | Sites | Fate |
|---|---|---|
| mvp-0.58 (already the floor) | `figures/prefetch_ledger.py:71` `FIGURE_WAIT_VERSIONS` test: redundant today | **delete** the tag test (switch `figures.prefetch.pressed_waits` §2.5) |
| mvp-0.59 facet-belief and robust-gate fixes | `learner/facet_state_reader.py:53`, `:79`; `substrate/projection_switches.py:30`; `ops/doctor.py:1729`; `diagnosis/probe_robust.py:50`. Row: `facet_state_reader.py:152`, `:439`, `:498` | vault-tag tests **delete** (the gate becomes the switch, then nothing, §2.5); row readers **keep** |
| mvp-0.60 grade channel | `attempts/grade_resolution.py:507` `grade_channel_fixes_on`; `attempts/attempts.py:2797`; `cli/grading.py:47-120` (the "below mvp-0.60" message) | **delete** (~15) |
| mvp-0.61 evidence reading (15 sites) | `attempts/replay_reading.py:37`, `:60`, `:101`, `:119`; `diagnosis/causal_attribution.py:1253`; `diagnosis/probe_episodes.py:1490`, `:1510`, `:1545`, `:1812`, `:1851`, `:1906`; `diagnosis/probe_evidence.py:637`; `goals/certification_cold_probe.py:131`, `:1476`; `substrate/compat/activity_backfill.py:200` | **delete** (~30) + callee `db/stores/probes.py:826-827` `qualifying_probe_observation_count` (the `_for_session` twin also feeds `scripts/voi_cap_report.py:56`: check). **Keep** `COLD_PROBE_POLICY_VERSION_V1` (12 readers of stored rows); only its selection at `:131` goes. `activity_backfill` is in `substrate.compat`: its change needs the compatibility note the playbook asks for |
| mvp-0.62 committed-check credit | `daily_plan/lesson_offer.py:357`; `daily_plan/objective_chooser.py:248` | **delete** (~5; the bare-config caller at `:248` checked) |
| mvp-0.63 section end | `reader/section_end.py:45` | **delete** (~2) |
| mvp-0.64 untaken episode end | `diagnosis/remediation.py:1566`; `scheduling/serving_exclusions.py:143` | **delete** (~4) + callee `pending_remediation_cold_item_ids` (one caller) |
| mvp-0.65 application order | `db/attempt_order.py:154`, `:162` | **delete** the selection; **keep** `LEGACY_ORDER` (a default in ~20 store and reader sites). Check each `attempt_order_for_version` caller passes the vault's tag and not a recorded epoch's (`learner/lesson_weight.py:542`) |
| mvp-0.66 lifecycle inputs | `attempts/lifecycle_inputs.py:60`, `:80`. Row: `:63` | vault-tag tests **delete** (~4); the row test **keeps** |
| mvp-0.67 mastery seed | `learner/mastery.py:618`; `learner/mastery_seed.py:72`; `substrate/rebuild_orchestrator.py:416` (~7); `substrate/state_sync.py:202` | **delete** (~12) |
| mvp-0.68 pad text | `pads/emission.py:297` | **delete** (~1) |
| mvp-0.69 inline checks | `intent/check_view.py:221`; `intent/inline_administration.py:86` (+ the `BELOW_TAG` code `:58`, `:995`); `scheduling/intent/serving.py:679`, `:711` | **delete** (~8); the desktop's mapping of `BELOW_TAG`, if any, goes too |
| mvp-0.70 probe router (14 sites) | `daily_plan/objective_chooser.py:1486` (the old FG1 decision, `:1489-1551`, ~62); `daily_plan/learner_probe.py:69`; `daily_plan/probe_continuation.py:114`; `diagnosis/causal_orchestrator.py:885` (`routed`, read at `:927`, `:932`, `:955`, `:1085`: the unrouted status path); `diagnosis/probe_controls.py:180`; `followup_run/router.py:194`, `:260-274`, `:361-460`; `learnloop_sidecar/context.py:757`; `learnloop_sidecar/handlers/remediation.py:141`, `:228` (~11), `:263`. Row: `diagnosis/probe_authority.py:53`; `scripts/probe_router_copy_counts.py:86` (a report) | **delete** (~150 to 250; the largest group after the upgrade code); the row test and the report **keep**. The `vault is None` path at `causal_orchestrator.py:885` needs a decision |
| mvp-0.71 label | §2.1 | |
| mvp-0.72 lesson-weight curves | `attempts/attempts.py:4350`; `learner/lesson_weight.py:541`, `:579`, `:1273`; `teacher/checks.py:185` | **delete** (~10) |
| mvp-0.73 forecast scoring | `attempts/attempts.py:5085`; `teacher/delayed.py:158` | **delete** (~3) |
| mvp-0.74 selected forecast | `adaptive_difficulty/surprise_forecast.py:71`, `:209`, `:236`; `learner/assessment_contracts.py:268` | **delete** (~6) |
| mvp-0.75 mastery facts | `attempts/attempts.py:4287`, `:4647`; `learner/lesson_weight.py:580` (the inferred trajectory, `:583-672`, ~90), `:1295` | **delete** (~100) |
| mvp-0.76 outcome fixes | `adaptive_difficulty/grade_forecast.py:108` (+ `view.raw_grade_after`); `adaptive_difficulty/surprise_forecast.py:99`; `attempts/surprise.py:138`; `learner/lesson_weight.py:1219`; `teacher/checks.py:143` | **delete** (~15) |
| mvp-0.77 probe-router fixes (10 sites) | `daily_plan/router_chooser.py:619`, `:781`, `:964`; `diagnosis/probe_episodes.py:1080-1081`; `diagnosis/probe_offer.py:391`; `diagnosis/voi_forecasting.py:151`; `router_objective/choose.py:196`, `:294`; `scheduling/scheduler.py:802`; `learnloop_sidecar/handlers/queue.py:690`; `router/mixture.py:176` (`logged_propensity(exact)`: the inexact form goes) | **delete** (~25) and `retired_value` (§2.2) |
| mvp-0.78 WB3 | `daily_plan/adherence/ignition.py:227` (bare-config caller); `pads/emission.py:298` | **delete** (~4) |
| mvp-0.79 revised probe readings | `diagnosis/probe_episodes.py:1550`, `:1854`; `diagnosis/probe_evidence.py:728` | **delete** (~4) |
| mvp-0.80 delayed generated | `attempts/delayed_check_exposure.py:149`; `learner/lesson_weight.py:1297`; `teacher/checks.py:156`; `teacher/delayed_generated.py:88` | **delete** (~6) |
| mvp-0.81 not right now | `daily_plan/put_off.py:31`; `scheduling/serving_exclusions.py:169`; `learnloop_sidecar/deferral_view.py:90`, `:118`; `learnloop_sidecar/handlers/adherence.py:232` | **delete** (~6). DTO shim: `lets_go` becomes always true; keep the key (constant) in this arc so no frontend change rides along, and put its removal on the UX list |
| mvp-0.82 input capture | `ai/input_capture.py:25` `enabled`, read at `attempts/paid_grades.py`, `cli/app.py:3395`, `diagnosis/causal_attribution.py:1933`, `diagnosis/copy_capture.py:27`, `:63`, `diagnosis/misconceptions.py:536`, `diagnosis/split/jobs.py:945`, `diagnosis/text_gaps/capture.py:23`, `learner_context.py:468`, `ops/doctor.py:506`; `substrate/rebuild_orchestrator.py:780` | **delete** the predecessor paths (~60, estimated). `enabled(None)` answers False by design today ("a caller with no vault keeps the predecessor's paths"): each such caller is decided in the step |
| mvp-0.83, mvp-0.84 | §2.1 | |
| mvp-0.85 to mvp-0.87 | `attempts/coldness_receipt.py:146`, `:1712`; `substrate/intervention_outcomes.py:188`; `attempts/reveal_verdict_job.py:59`; `db/stores/reveal_verdicts.py:51`; `decider_judgments.py:141`; `tutor/tutor_qa.py:1349`, `:1406` | **keep**: at or above the recommended floor |

Other gates total: ~105 sites to mvp-0.84 (the label's 20 aside); ~1,000 to 1,400 src lines with their predecessor callees (estimate:
the measured callees above come to ~400; the probe-router, capture and evidence-reading groups are the uncertain
part).

### 2.5 Kill switches at or below the new floor

The tagged switch table has no switch for mvp-0.60 to mvp-0.86 (no kill switch by default since 2026-11-16). Moving
the floor puts two more tagged switches at or below it, which `tests/test_kill_switches.py:281` then requires to be
removed or listed with a reason:

- `facet_diagnostic.canonical_belief_fixes` and `probe.episode.robust_gate_fixes` (mvp-0.59,
  `config/kill_switches.py:120-121`): the floor-move step lists them on `KEPT_BECAUSE_AT_OR_BELOW_THE_FLOOR` ("until
  the mvp-0.59 step, after the owner's report"); that step retires them into `RETIRED_FIELDS` with their gates
  (`facet_state_reader.py:44-80`, `probe_robust.py:44-53`, `projection_switches.py:30`, `doctor.py:1722-1740`), and
  `ROBUST_GATE_FIX_VERSIONS` and `FACET_BELIEF_CORRECTION_VERSIONS` go where no row reads them.
- `figures.prefetch.pressed_waits` (mvp-0.58, on the list since the table landed): can go in the same step.
- `mastery.irt.difficulty_from_prior` (UNTAGGED, `:143`): §2.1.

The owner's `scripts/vault_report.py` must show no live vault setting any of them to a non-default value first (§3).
The other switches on the kept list are untouched by this arc.

### 2.6 Size, all together (floor mvp-0.84)

| Part | src | scripts | tests (roughly) |
|---|---|---|---|
| The label (§2.1) | ~480 | 1,317 (Q5) | ~1,500 (measurement tests) + ~600 (predecessor halves) |
| Floor code (§2.2) | ~265 net | | `test_version_floor` edited |
| Upgrade-only (§2.3) | ~900 | | ~900 |
| Other gates (§2.4) | ~1,000 to 1,400 | | ~1,000 to 1,500 |
| **Total** | **~2,600 to 3,000** | **1,317** | **~3,000 to 4,500** |

## 3. What the owner does before the floor moves

Agents never open the owner's vaults; these are the commands for the owner (or the orchestrator on the owner's
word). Run them from a checkout of **today's** origin/main (it still upgrades from mvp-0.58), **before** the
floor-move landing. `$VAULT_DIR` is the directory that holds the live vaults (CLAUDE.md names it and the three live
vaults); `$EMPTY` is an empty scratch directory, so no provider config is read and no model can be called.

1. **Report, read-only** (opens nothing through the app; prints tags, migration heads, journals and set switches):

   ```
   uv run python scripts/vault_report.py $VAULT_DIR/<name> ... [--json]
   ```

   Send back each vault's tag and the lines under "tagged switches set" and "other kill switches set". The step-0
   landing (§5) first adds the eight label config keys to the report, so it also shows whether a vault sets
   `mastery.irt.eb_difficulty_enabled = true` or another of them.

2. **Copy each live vault** (backup API, into the gitignored `fixtures-local/`):

   ```
   uv run python -c "from pathlib import Path; from learnloop.db.copies import copy_tree_with_databases as c; \
       c(Path('$VAULT_DIR/<name>'), Path('fixtures-local/floor2/<name>'))"
   ```

3. **Upgrade the copy in isolation and check it:**

   ```
   ISO="env -i PATH=$PWD/.venv/bin:/usr/bin:/bin HOME=$EMPTY LEARNLOOP_CONFIG_DIR=$EMPTY LANG=C.UTF-8"
   C=fixtures-local/floor2/<name>
   $ISO learnloop rebuild --shadow --json --set algorithms.algorithm_version=mvp-0.84 --vault $C   # what changes
   $ISO learnloop upgrade --to mvp-0.84 --vault $C
   $ISO learnloop doctor --vault $C
   $ISO learnloop rebuild --shadow --json --vault $C      # a second rebuild: expect no delta
   uv run python scripts/vault_report.py $C               # expect mvp-0.84
   ```

   From mvp-0.70, say, the walk runs eight whole-vault rebuilds (the rows mvp-0.71 to mvp-0.76, mvp-0.79 and
   mvp-0.83) and the mvp-0.82 capture activation, which runs the predecessor's rebuild first; a vault below mvp-0.65
   adds those rows' rebuilds and reconstructions. None calls a model. On a large vault this takes a while. The shadow rebuild does not run the activations' legacy
   reconstructions, so the copy's upgrade is the real test.

4. **Upgrade the live vault** once the copy is clean: stop the desktop app, the phone host and the MCP server;
   take a backup copy as in step 2 into the backup directory; then

   ```
   uv run learnloop upgrade --to mvp-0.84 --vault $VAULT_DIR/<name>    # or without --to, for the head
   uv run learnloop doctor --vault $VAULT_DIR/<name>
   ```

   Upgrading to the head (mvp-0.86) instead is fine and is the owner's choice; it turns on reveal adjudication.

5. **Report again** (step 1) and send it. The floor-move landing waits until every live vault shows mvp-0.84 or later.
6. **Owner-lane copies** (`LEARNLOOP_OWNER_VAULTS`) are remade from the upgraded vaults afterwards: a copy below the
   floor is refused like the vault.
7. **Retired vaults** (at mvp-0.6 and mvp-0.8) are refused already and stay so; their route is the two hops of §1.3.

After the landing, the desktop app is rebuilt and the phone host restarted, as for every landing. A vault the owner
missed then shows the refusal of §1.3 and nothing else happens to it.

## 4. Ledger consequences

- **H6-1** (the field success head's `+difficulty` arm keys on `difficulty_source == "solver_panel"`, so new PF items
  fall outside it). Not tag-gated: the floor does not touch it. Options: (a) feed the arm from the panel's recorded
  rates, as AD's `z_panel` does: a new input to an offline comparator, its predictor version (C2) moves deliberately;
  (b) retire the arm: C2's `success_head+difficulty` entries go, the CLI's abstention and the coverage count go;
  (c) leave it: it covers fewer items over time and carries no item information at the retired seam (its `b` is 0).
  Recommendation: (b), folded into H3-R11's step.
- **H6-2** (the router decision state's config digest hashes the plain dump, so a config retirement moves it). The
  floor arc retires eight label fields and up to three switches, so it **moves again** in the journey golden's two
  decision states. Options: (a) an explicit view: the plain dump with the fields retired since the digest began put
  back, registered with the identity pins (a list to extend on every retirement, one more pinned site); (b) record
  it as provenance only, drop the "no move at a fixed input" invariant for it, and normalize it in the journey
  golden as `versions.code` already is (`tests/diagnosis_journey_helpers.py:46-47`): nothing reads it, so the cost is
  the invariant; (c) leave it open and regenerate the golden in each retirement step. Recommendation: (b), landed
  before the floor arc's first config retirement.
- **H3-R11** (the field's historical features restore the label's `b`, an LLM label still adds observation noise, the
  V1 payload sends the scalar). Its reads are not tag-gated, so **the floor neither decides nor removes them**.
  Options, as the mvp-0.71 record put them: (a) from a new tag, build the field's model features with no item term
  and no label noise, keep the historical `difficulty_b` as provenance, name the absent item term in the V1 payload,
  version the comparator's inputs: costs one tag, one whole-vault rebuild of the field's DERIVED rows
  (`facet_outcome_observations`), deliberate C2/C2p moves and the challenger's recorded forecasts keep their old
  version; it lets the label's last readers other than the frozen hash go once a later floor passes that tag;
  (b) leave the field as it is: no cost now, but the label's fields keep live readers indefinitely and the comparator
  scores an item term no other model uses; (c) retire the field comparator's label features without a tag: not
  allowed (it changes recorded forecasts and derived rows at a fixed input). Recommendation: (a), after this arc,
  with H6-1 (b) in the same tag.
- **H-6** (ties broken by position in `LaneQuotaChooser` and the router's top-k): accepted at arc H's close
  (2026-12-05). The floor changes nothing about it: every vault at the floor already serves without the label, so
  ties are as frequent as they have been since mvp-0.71. Stays accepted; reopen only on its own criterion.
- **D-24** (two harnesses pinned below the floor): unchanged in kind; their outputs shift as gates go (§2).
- New rows this arc opens are numbered `F2-n` in the ledger.

## 5. Step plan

Each step lands from a clean worktree after its gate; none needs an algorithm tag or a migration, since nothing a
vault at or above the floor derives changes. The proof for every deletion is the usual one: the removed branch was
unreachable at or above the floor (an AST check that it is guarded by a gate now always true, recorded in the step),
plus the gate.

| Step | What | Gate | Flags |
|---|---|---|---|
| **F0** | H6-2 settled (Q4); `scripts/vault_report.py` reports the eight label config keys | the affected set; `test_vault_report.py`; identity pins | the journey golden's digest stops moving (option b) |
| *owner* | §3 on every live vault; report sent | — | upgrades stored state (the designed successors), on copies first |
| **F1: the floor** | `OLDEST_SUPPORTED` = mvp-0.84; the 26 rows go (activations kept until F3, unreferenced); two-hop route in `version_floor`, the CLI text; the two mvp-0.59 switches on the kept list; ADR-019 (new section "The second floor"), the playbook's step 8, `Algorithm Versions and Reproducibility`; `test_version_floor` (BELOW is mvp-0.83; both hops), `test_upgrades`, `test_kill_switches`. The orchestrator tags the parent `pre-floor-mvp-0.84` and pushes it with the landing | landing gate | refuses every vault below mvp-0.84 at every door: the owner step must be done |
| **F2: the label** | §2.1 (mastery, EB, AD, exam strata, config into `RETIRED_FIELDS`, the untagged switch, the H2 scripts per Q5) | affected set + identity pins, retired-config identities, effective defaults, `test_difficulty_kinds_apart`, structure ratchets; owner lane on the upgraded copies | identity shapes regenerated (§1.6); `C1.legacy` per Q6; effective defaults golden |
| **F3: upgrade-only code** | §2.3 | affected set + `test_upgrades` | none: unreachable code |
| **F4: mvp-0.59 to mvp-0.64** | §2.4 rows mvp-0.59 to mvp-0.64; the three switches into `RETIRED_FIELDS` | affected set + identity pins + effective defaults | effective defaults golden; any `legacy` identity arm crossing these gates |
| **F5: mvp-0.65 to mvp-0.69** | §2.4 | affected set; `mastery_seed_replay.json` arms below the floor | journey cases pinned below the floor (§1.6) |
| **F6: mvp-0.70 and mvp-0.77** (the probe router and its fixes) | §2.4; `retired_value` | affected set + the journey golden; `test_probe_router_report.py` | the four journey cases at mvp-0.69 move to the head or go; the `vault is None` path decided |
| **F7: mvp-0.72 to mvp-0.82 rest** | §2.4 (lesson weight, forecasts, WB3, revised readings, TE6, not right now, capture) | affected set | `input_capture.enabled(None)` callers decided; `activity_backfill` compatibility note |
| **F8: close** | the arc's adversarial review and one fix round (owner rule, per phase); the landing gate, the arc-close gate and the durability lane; the status row, ledger rows, the generated vault references | full gates | — |

F2 can go before F4 to F7 because it is the owner's motivation; F4 to F7 are independent of each other and can land
in any order or be merged into fewer landings if each stays reviewable (each is a few hundred lines). Risks:

- **A missed live vault.** After F1 it is refused, with the route. Nothing is lost; it is upgraded through the tag.
- **A caller without a vault** taking the head path after a deletion (§2's first trap): the per-step list.
- **A test that passed by testing the predecessor** under the allowance, now deleted with its branch, may have been
  the only test of a property the head path also has. Each step checks that the head-path twin exists before
  deleting a predecessor test.
- **The owner's upgrade itself** runs rebuilds that change stored projections, as each successor's record described;
  the copies show it first. This is the only step that changes stored history, and it is the owner's.
- **Two route tags** must both stay on origin forever; a clone without tags cannot follow the route (the refusal
  names the tags; `git fetch --tags` is the fix, and the message could say so).

**Nothing in F1 to F8 changes stored history, a rebuild result for a vault at or above the floor, or an `init`-arm
identity.** What moves: identity shapes (F2), the effective-defaults golden (F2, F4), tagless `legacy` identity arms
(F2, F4 to F7, per Q6), the journey golden's old-tag cases (F5 to F7), and H6-2's digest unless F0 settles it.

## 6. Open questions for the owner

1. **The floor.** mvp-0.84 (every label gate, three upgrade rows left at mvp-0.87), mvp-0.71 (mastery's half only), or the head
   (empties the upgrade table, requires reveal adjudication)? *Recommendation: mvp-0.84.*
2. **The tag's name.** `pre-floor-mvp-0.84`, placed on the floor move's parent, with `pre-floor` left as it is?
   *Recommendation: yes.*
3. **H3-R11 and H6-1.** (a) a field-comparator tag with no item term and no label noise, retiring the `+difficulty`
   arm; (b) leave the field reading the label; feed the arm from the rates instead? *Recommendation: (a) with the arm
   retired, as its own step after this arc.*
4. **H6-2.** (b) provenance only, normalized in the golden; (a) an explicit pinned view; (c) regenerate each time?
   *Recommendation: (b), before F2.*
5. **The H2/H3 measurement scripts** (`difficulty_four_way.py`, `difficulty_receipt_coverage.py`,
   `label_retirement_counts.py`) and their tests: delete, or keep for the record? Their arms need the predecessor
   path the floor removes. *Recommendation: delete; the records keep their results.*
6. **Tagless identity arms** (`C1.legacy` and any `legacy` arm that reaches a deleted gate): drop them, or keep a
   tagless branch in the code so their bytes hold? *Recommendation: drop them; no vault computes them since D1.*
7. **`mastery.irt.difficulty_from_prior`** is an untagged switch, so its removal needs you by name. Is your Q10
   decision ("delete in one commit at the floor") that? *Recommendation: yes.*
8. **The mvp-0.59 switches** `facet_diagnostic.canonical_belief_fixes`, `probe.episode.robust_gate_fixes`, and
   mvp-0.58's `figures.prefetch.pressed_waits`: retire them with their gates once your report shows no vault sets them
   off? *Recommendation: yes.*
9. **The seam's signature.** Collapse `item_irt_params` and `resolve_item_irt_params` into one label-free function
   and change its 14 callers, or keep both signatures with ignored parameters? *Recommendation: collapse; same
   values.*
10. **`ItemParameterState`**: its model, reads and upsert go in F2 and the table waits for arc J (already on its drop
    list pending your approval)? *Recommendation: yes; approve the drop with arc J.*
11. **Retired vaults**: leave them below the floor (the route stays documented), or upgrade them now through both
    hops? *Recommendation: leave them.*
12. **Order**: F0, your upgrade, F1, the label (F2), the upgrade-only code (F3), then the other gates (F4 to F7)?
    *Recommendation: yes.*

## 7. Checked, and not checked

**Checked at `034fb46dc7`:** the floor's constant, refusal, route and tag annotation; the upgrade table and every
activation's helpers and their other users; every tag predicate and set use in `src/` and `scripts/` (AST scan, 133
sites to the head), with the callees named above read; the label's seam, EB path, AD signal path, exam strata and
config readers; the kill switch table and kept list; the identity-shape generator's treatment of `RETIRED_FIELDS`;
which goldens and journey cases record old tags; the two tracked fixtures' tags; the test counts in §1.5.

**Not checked:** the owner's vaults' current tags (agents do not open them; the status file records only copies
upgraded during H3 and H6); the exact predecessor-only callee sizes for the probe-router, capture and
evidence-reading groups (estimated); whether `C2.mastery_ekf.legacy` is the placement predictor's hash; whether the
desktop maps the `BELOW_TAG` inline-check error; the callers of `attempt_order_for_version` in `lesson_weight` (vault
tag or recorded epoch). No test was run, no vault, copy or private file was read, and no model was called.

## 8. F1, as built (2026-12-07)

On origin/main `253a0f832a` (mvp-0.87, migration head 282), merged into this branch before the step. No gate
removed, no algorithm tag, no migration, no identity pin or golden moved.

**What changed**

- `algorithm_versions.OLDEST_SUPPORTED` is `EXAM_STRATA_RETIRED_ALGORITHM_VERSION` (`mvp-0.84`).
- `ops/upgrades.UPGRADES` keeps three rows (`mvp-0.85` whole-vault rebuild, `mvp-0.86` and `mvp-0.87` projections);
  the 26 rows `mvp-0.59` to `mvp-0.84` and their tag imports go. As §5 planned, the six legacy activations and their
  helpers stay, unreferenced by production, until F3.
- `version_floor`: `FLOOR_ROUTE` (`(None, "pre-floor")`, `("mvp-0.58", "pre-floor-mvp-0.84")`), `route_tags`, and
  `upgrade_commands` joining the hops; `SECOND_FLOOR_TAG`. The refusal reads exactly as §1.3 for a vault between the
  floors; below `mvp-0.58` it names both tags ("the code tagged pre-floor, then the code tagged pre-floor-mvp-0.84,
  have it") and both hops' commands, the mvp-0.12 guard caveat on the first. The CLI's `upgrade --to` help and its
  unknown-target message, `activation_journal`'s and `ops/upgrades`' docstrings name the route through the helper.
- `scripts/vault_report.py`: the default `--floor` is `OLDEST_SUPPORTED` (still `mvp-0.84`).
- `tests/test_kill_switches.py`: the two `mvp-0.59` switches on the kept-because list until F4.
- ADR-019 amended in place (a section "The second floor", the decision's value, the route, the restore steps), as D3
  and D6 amended it; the playbook's step 8; `Algorithm Versions and Reproducibility`.

**What differs from this note**

- *The floor move breaks tests after all* (§1.5 said none). Three kinds, all fixed in F1 without deleting a test:
  1. **An upgrade across a removed row** finds no row (`ValueError: no upgrade to 'mvp-0.7x'`, or a
     `StopIteration` where a module looks a row up). New `tests/below_floor_upgrades.py`: the 26 rows rebuilt from
     the kept activations (`BELOW_FLOOR_UPGRADES`, `ALL_UPGRADES`, `link_for`), the fixture `below_floor_upgrades`
     that puts them back in `upgrades.UPGRADES` for one test, and `install(root)` for a process a test spawns (it
     also registers that process's allowance). 24 test modules use it (`pytestmark` or a module-level lookup) plus
     `tests/writer_fence_helpers.py`; `tests/helpers.head_vault_at_latest` (the head fixture's walk through the
     capture activation) passes `links=ALL_UPGRADES`. Each use goes with the gate or activation it exercises.
  2. **A copy of a module-scoped vault below the floor**, made in a later test, is outside that test's allowance
     (the allowance is per test). Six modules whose shared vault is at `mvp-0.70`, `mvp-0.71` or `mvp-0.82`
     (`build_vault`'s default is `mvp-0.70`) gain an autouse fixture registering it: `test_difficulty_four_way`,
     `test_difficulty_receipt_arms`, `test_difficulty_receipt_coverage`, `test_surprise_reads_ad_forecast`,
     `test_ad_surprise_kl_script`, `test_offline_policy_readiness_script`; `test_ad_label_signal_retired` registers
     its two copies. The last two scripts are not about the label: F2 should move their vaults to the head when
     `build_vault`'s predecessor default goes with the four-way replay.
  3. **The owner's walk** (`tests/test_writer_fence_recovery.py`'s `OWNER_TAG`, `mvp-0.61`, "the tag the owner's live
     vaults are at") is now `OLDEST_SUPPORTED`: after the move the owner's vaults are at the floor or later.
- `tests/test_upgrades.py` and `tests/test_ad_denial_log.py` parametrize over the three rows: 24 cases per row, so
  624 fewer cases than over 29.
- The three H2/H3 measurement scripts are **not** deleted here (the owner approved it, but `scripts/ad_surprise_kl.py`
  and `scripts/reveal_adjudication_stored.py` import from `difficulty_four_way.py` and many tests share
  `tests/difficulty_replay_helpers.py`); that is F2's.

**Checks.** `scripts/affected_tests.py --base origin/main` selects every test (`version_floor` is imported by
`tests/conftest.py`), so per the orchestrator's rule the step ran a selection instead: 288 test files naming a tag in
[mvp-0.58, mvp-0.84) or the floor, the table, the allowance or a shadow rebuild, with the structural set (architecture,
structure ratchets, test layout, identity pins, effective defaults, CLI surface, retired-config identities, kill
switches, table roles), then 35 files reaching old tags through a helper; every failure was fixed and its file rerun.
The full landing gate is the orchestrator's.

**The owner lane at the floor (2026-12-08).** The orchestrator upgraded backup-API copies of the owner-lane copies
(at mvp-0.58) to mvp-0.84 with main's code (`learnloop upgrade --to mvp-0.84`, exit 0; `doctor`, exit 0). On F1
against fresh copies of that set, five owner-lane tests failed; main's own code (pre-F1) fails the same five on the
same copies, and none of the readers involved changed in F1. All five share one cause, the mvp-0.61 row
(`Link(mvp-0.61, whole_vault_rebuild)`, the evidence reading fixes, ledger K5-8): from that tag a rung-variant request
(a `self_report` attempt that `rung_variant_requests` names) writes no FSRS review of its item, live or on replay;
below it, it did. The copies' history had been derived below mvp-0.61, and the upgrade re-derived it under the fix.

- `test_placement_fixture_copies.py`, three tests on arxiv_v2: their one placement-hole LO's item has exactly one
  attempt, a request; re-derived, the item has no last attempt, no due time and no stability and the LO no evidence,
  so it starts as new material at every tag and the copies hold no hole case. The tests now assert that the LO is
  served (as new material under placement, at the latest tag, and at the old tag with the switch off) instead of
  stranded; the hole stays pinned on a synthetic vault (`tests/test_placement_unevidenced_return.py`).
- `test_intent_recall_targets.py::test_the_anchor_reproduces_every_stored_due_at_on_fixture_copies`: a reader that
  kept the pre-K5-8 rule. On linear_algebra 53 items are checked and 7 drift; each drifting item's anchor is a request
  (8 `self_report` attempts, all 8 requests, 7 of them anchors) made 10 s to 2,089 s after the review that set
  `due_at`, and each drift is that gap plus the review's sub-second part (`due_at` is the earlier review plus
  stability × factor, factor 1.0). `scheduling/intent/recall_targets.anchors_from_attempts` counts any unprimed
  `self_report` as an FSRS anchor, so under a recall target other than 0.90 an item with a request scales from the
  wrong anchor (by seconds to about 35 minutes on the copies). Ledgered by the modelling-paper findings stage as
  MP-26 and fixed by that stage's tagged successor, not here: the linear_algebra case is a strict xfail naming MP-26
  (it fails the strict mark once the fix lands, and the mark goes then). On arxiv_v2 no item holds a due time at
  the floor (its 3 `self_report` attempts are all requests, and its only anchors are 2 of them), so the test had
  nothing to reproduce and failed only its own "checked > 0" guard; it now skips there, saying so.

## 9. F2 and F3, as built (2026-12-08)

Branch `refactor/floor-f2`, from origin/main `46e156e8cc` (F1 landed), with origin/main `a57dfd0cf7` (the AD coupling
landing, untagged) merged before the final runs. No algorithm tag, no migration. Seven commits, each with its own
targeted tests; the full gates are the orchestrator's.

**F2a, the H2/H3 measurement scripts (Q5).** `scripts/difficulty_four_way.py`, `difficulty_receipt_coverage.py` and
`label_retirement_counts.py` go with their four test files and the arm-(f) case in
`test_lesson_weight_facts_integration.py`. What `scripts/ad_surprise_kl.py`, `offline_policy_readiness.py` and
`reveal_adjudication_stored.py` imported from the four-way script (reading AD events from an owner copy, digests, the
private-output and live-vault guards) moves unchanged to `scripts/owner_copy_io.py`. *Differs from §2.1:*
`tests/difficulty_replay_helpers.py` stays: ten other test modules build their vaults with it.

**F2b, mastery's seam.** `item_irt_params(config)` returns `(irt.discrimination_default, 0.0)`;
`resolve_item_irt_params` and `update_item_difficulty` go and their 13 callers call the seam. The EB step, the
`item_parameter_state` prior field and read, `BeliefUpdate.next_item_parameters`, `db/records.ItemParameterState` and
its store methods go (the table stays, arc J's); the recorded-curve branch in `attempts.py`; the label branch of
`learner/calibration.py`; the placement predictor's version hash keeps the constant `"item_term": "none"`. The nine
`MasteryIRTConfig` label and EB fields go into `RETIRED_FIELDS` with their defaults (*differs from §2.1:* `b_abs_max`
too, a clamp only the deleted step read); the untagged switch `mastery.irt.difficulty_from_prior`, its registry rules
and the vault report's row for it go. Moved on purpose (C1, Q6): identity shapes (`MasteryConfig`,
`MasteryIRTConfig`); `identities.toml` `C1.legacy`, now the label-free bytes, equal to what main's code gives at the
head tag; the retired-config identity test's three recorded `live_mastery` hashes, each equal to main's code at the head
tag; the effective-defaults golden (nine lines); the grade-application golden (44 `"item_parameter_state": null`
fields); the VOI restore golden's integration half (its mvp-0.21 scenario read the label). Predecessor tests go
(`test_item_parameters.py`, `test_irt_end_to_end.py`, the label halves of `test_irt_difficulty.py`,
`test_data_capture_a6_delayed_pick.py`, the te5 label-graded upgrade); `test_assumed_known` and `test_calibration`
are re-seeded to reach the same states without a label.

**F2c, surprise.** `compute_surprise` keeps one path (the forecast recorded at grade time, clipped after the shift):
`record_source`, `direct` and the unclipped centre go, with `forecast_clipped_after_shift` and
`surprise_forecast.py`'s early returns. No pin or golden moved.

**F2d, AD.** `label_signal` goes from `Bank`, `predict`, `serve`, `signal_vector`, `build_row`, the repeat receipts and
the report; `successor.label_signal_read`, `ReplaySettings.label_signal`, `label_retired`, `ad_label_signal_retired`
and their sets go (the tag constants stay). The serve writes the "retired" unavailable `z_llm` row as since
mvp-0.83; `_frozen_signals` skips a frozen `z_llm` unconditionally; `key()` still emits `"label_signal": false`.
*Differs from §2.1:* `ReplaySettings.kl_measure` stays a field (a vault's settings set it; default settings, an offline
harness's, keep their traces). Moved on purpose: `identities.toml` `EPp-repeat.keys` (the pin built the predecessor's
receipts with `ad_priors_v1`; the new bytes equal main's code with the label off); after the merge, the coupling
landing's golden `tests/goldens/ad_coupling_off.json` (57 of 68 digests: it replays default settings, which carried
the label; main `a57dfd0cf7` with `label_signal=False` computes exactly the rewritten bytes, and with its default
still reproduces the original file).

**F2e, the exam strata.** `_difficulty_stratum`, `_DIFFICULTY_STRATA`, the stratum tie-break, the `stratify` flag,
`exam_strata_retired` and its set go; a standing pool still reports the strata its rows recorded. *Differs from §2.1:*
`scripts/exam_pool_strata_compare.py` (H5's measurement of the pools with and without strata) goes too, as Q5's
scripts did: it cannot run without the strata. No pin or golden moved.

**F3, upgrade-only code, in part.** Five activations of their own go with what only they used: mvp-0.65
(`rank_legacy_attempts`), mvp-0.66 (`record_legacy_lifecycle_inputs`, `reconstructing_legacy_lifecycle_inputs` and
its context variable), mvp-0.67 (`record_legacy_mastery_seeds`, `reconstructing_legacy_mastery_seeds`,
`note_rebuilt_seed` and its two replay call sites), mvp-0.72 (`snapshot_grade_curves` with its two private helpers,
and the activation transaction's `snapshot` hook, which only it used), mvp-0.79 (the activation; its
`reproject_revised_probe_beliefs` stays for regrade and the CLI). The rows they wrote stay and are read as recorded
(`legacy_order_unknown`, `legacy_reconstructed`, `missing_at_upgrade`, `reconstructed_at_upgrade`). Their tests go
(12 tests in seven modules, each named for the upgrade it ran); `tests/below_floor_upgrades.py` gives their rows the
plain whole-vault rebuild each ended with, so a test that still crosses one of those tags tests its gate, never the
activation. No pin or golden moved.

**Below-floor tests the label-term selection missed.** F2b's selection followed the label's names; a sweep of every
test file naming a tag below the floor, and of the users of helpers that default to one, found eleven more whose
premise was a below-floor vault scored through the label, or surprise scored against mastery below mvp-0.71. Each
keeps its subject: `test_reading_paths` compares today's queue with a twin vault, as it already did the plan (its
a76c8358a golden queue was label-scored); `test_curriculum_c1_fix_round3` checks C1's move at the head, where the item
now wins the next step; `test_field_workbench_signals` takes the shared `assumed_known_helpers.FAST_TRACK`
(`test_assumed_known`'s sharper observation); `test_probe_belief_posterior` reads the live posterior after a high
score at the head (a mid score is symmetric without an item term); `test_probe_orchestration_remainder` and the two
RO1 modules grade without AD's forecast, so surprise is mastery's, as it was at the tags they compare;
`test_reader_rw3a_landing`'s new-pick-block case runs at the head, and `test_router_r2bc_landing` drops that case
(no budget at mvp-0.23 or mvp-0.24 gives an open plan without the checked item once the label is gone).

*Not done, and why:* the capture activation (`legacy_diagnosis_inputs_then_projection`, `db/stores/legacy_captures.py`,
537 lines) and `rebuild_orchestrator`'s below-capture branch stay. The migration-head fixture is at `mvp-0.6`;
`tests/helpers.head_vault_at_latest` brings it to the head only through that activation (it runs the predecessor's
replay, which appends the hypothesis versions a later rebuild needs, then freezes the captures), and tests that build a
vault below the capture tag rebuild through the branch. Built without them, the head fixture's later rebuilds refuse
(`replay hypothesis has no recorded version`). **Decided (orchestrator, 2026-12-08, with the review's agreement):
keep them for now.** Removing them is a later step, with two options: upgrade the tracked head fixture to the floor
(with the capture activation of main's code, under the fixture procedure), or let the tests below the capture tag go
first (F7), after which nothing walks the fixture through the activation.

**The review's fixes (2026-12-08, after merging origin/main `8453bb5a2c`).** (1) A shadow rebuild re-validates its
candidate config from a plain dump, which leaves retired fields out, so a config setting the nine retired mastery
fields away from their defaults gave a candidate whose placement-predictor identity differed from the vault's
(`01b3d750…` against `1cccd596…`). `config.retired.carry_retired_values` now gives the candidate the baseline's
remembered values (a subtree an assignment replaced keeps its own); a round-trip test with non-default retired fields
failed before the fix, and assigning a retired path is still refused. (2) The deleted upgrade tests also asserted how
supported tags read what those upgrades wrote. Three supported-tag tests now seed the recorded rows directly and
assert the readers: reconstructed mastery seeds stand and a later starting level seeds nothing
(`test_mastery_seed_replay`), reconstructed lifecycle inputs stand and a reopened sibling reaches only new answers
(`test_rebuild_closed_row_answer`), and the lesson fit reads frozen curves as recorded and falls back where none was
recorded (`test_teacher_te5_grade_curves`, both cases). Each fails when its reader is mutated to ignore the recorded
row. (3) The comment on mastery's pair says why it re-derives it while the lesson fit reads the frozen pair. (4) The
records that run the deleted measurement scripts name `pre-floor-mvp-0.84` as the checkout to reproduce them.

**The landing gate's 16 failures (2026-12-08).** Every one ran below the floor, and each was checked against main
`59f22d8715` run with the gates F2 removed answering as at a supported tag: the results are identical, so nothing
at or above mvp-0.84 moved. The R2 route requests (pinned at mvp-0.24, below the objective router) moved only in two
topics' label-derived predicted-success values, byte-identical to main with the label not read: re-pinned with that
reason. Eight journey-golden cases at mvp-0.7, mvp-0.21 and mvp-0.69 moved in predictions and surprise: those entries
re-recorded (the head's cases did not move). Five placement and quick-check tests whose helper defaults to mvp-0.70
needed the label to reach the fast-track threshold in two answers: they run at the head with the shared sharper
observation. One follow-up test at mvp-0.69 drew a lesson offer instead of its ready item once candidates were
valued without the label (its draws are seeded by its node id): it keeps the mix from drawing a stop or offer and
asserts its premise. A wider sweep then ran the 839 test files the import graph selects for the changed src (all but
the conftest-imported repositories module, whose only change is the removed item-parameter methods) that no earlier
selection had run: 10,437 passed, none failed.

**Where this stops.** F4 (the mvp-0.59 to mvp-0.64 gates) retires the three switches
`facet_diagnostic.canonical_belief_fixes`, `probe.episode.robust_gate_fixes` and `figures.prefetch.pressed_waits`,
which the owner tied to the vault report (§6) and which this task left out; the rest of F3 needs the decision above.
F5 to F7 come after F4 in the design's order and each carries a flagged decision of its own (§5).
