# H6: the difficulty label's writers and DTOs stop (arc H)

Branch `refactor/h6-label-writers`, from H5's tip `6f101982f8` (mvp-0.84, migration head 280). The design is
[refactor-h3-h6-design.md](refactor-h3-h6-design.md) §6 (with §3.4, Q8 and Q10 on the version floor). The owner said
"Go ahead with H4-H6" on Dec 3 and took the recommendations. **No tag, no migration, no config key, no kill switch.**
Nothing stored is rewritten and no projection, served choice or compared hash moves at a fixed input (shown per part
below); the one provenance hash that moves is named in "Pins and goldens".

The label is `PracticeItem.difficulty` and `LearningObject.difficulty_prior` (0 to 1), with `difficulty_source` beside
them, and `pf_candidates.difficulty`. FSRS's D (`practice_item_state.difficulty`, `PracticeItemStateDto.difficulty`,
`activity_card_state.difficulty`, `family_memory_state.difficulty`, the card lineage's `informed_difficulty_prior`,
which seeds FSRS D) and AD's own quantities are not the label and are untouched.

| Commit | What |
|---|---|
| `faecba72f3` | AD's `z_panel` availability from the panel's recorded rates, not the `solver_panel` marker (H5-2), and its proof |
| `e8aa6e3e4c` | Writers stop: PF, the golden path fixture, recall calibration, a stored proposal's label, a measurement correction's copy; the frozen hash input pinned |
| `2546782b9a` | DTOs and displays go: sidecar, desktop, terminal app (H1-1) |
| `a1c89d4e0b` | Dead config into `RETIRED_FIELDS` (H4-1, H5-1) |
| `ee468335a0` | The journey golden's decision-state config hash after that retirement |
| `7c3dee6379` | AD's event readers take the vault's label flag (H4-2); the fresh/upgraded comparison (H4-3); the pair request's wording (H5-3); `SYSTEM_AXES` kept |
| `feb1bbdb9a` | Structure ratchets: H5's two lowered numbers |
| this commit | This record, the status row, the ledger, the vault note |
| next | The vault's generated references |

## Every remaining writer, DTO and display of the label, and its fate

Found from H1's guard (`tests/test_difficulty_kinds_apart.py`, which ends accurate: its table is the list of every
AST read of `difficulty`/`difficulty_prior` in `src/`), widened by `git grep` for `difficulty_source`, `llm_estimate`,
`solver_panel`, `"difficulty":`, `difficulty=` and `difficulty_prior` across `src/`, `apps/learnloop-tauri/src`,
`src/learnloop_mobile` (the phone page), `src/learnloop_mcp` and `src/learnloop/tui`, and by reading every site that
builds a new item from another item's dump (`model_dump` beside `upsert_practice_item`).

### Writers

| Site | What it did | Fate |
|---|---|---|
| `ops/pf_generation.py` `_finalize_difficulty`, `panel_difficulty`, `DIFFICULTY_BOUNDS` | offset the parent's label by the panel's rates through `difficulty_prior_scale` | **Gone.** `_record_parent_rate` records the parent's rate beside each rated survivor's (`panel_json`: `variant_rate`, `parent_rate`), which is what `z_panel` reads. `difficulty_basis` leaves new panels (it named how the label was derived) |
| `ops/pf_generation.py` `Candidate.difficulty`, `_candidate_from_row`, `_write` | carried the value and wrote `difficulty`/`difficulty_source = "solver_panel"` on the row | **Gone**; new rows leave both columns NULL. A resumed job's stored value is left as written, and not published |
| `ops/pf_publish.py` `build_item_payload` | copied the row's value and the marker onto the new item | **Gone**: a PF item is written without the fields |
| `curriculum/golden_path_fixture.py` (item `difficulty`, LO `difficulty_prior`) | the demo vault's authored labels | **Gone** |
| `learner/recall_calibration.py` synthetic item | `difficulty: 0.55` | **Gone** |
| `content/proposals/patches.py` (practice item and LO compile) | a proposal stored before H5's schemas lost the fields still carried them, and applying it wrote them | **Dropped on apply** (`_LABEL_KEYS`); an existing entity keeps its own value as written |
| `attempts/measurement_corrections.py` | the corrected item (a new item) copied the source's label from its dump | **Not copied**; fields the owner's corrected YAML names are theirs (a hand edit, like editing the YAML) |
| `content/authoring/exercise_authoring.py` | the import summary's `"difficulty": None` | **Gone** with its DTO |
| `vault/writer.py` (`difficulty_prior`, `difficulty_source`, `difficulty` in the order lists) | YAML key order | **Stays** while the fields exist |
| `db/stores/pf.py` `_CANDIDATE_COLUMNS`; AD's `column_classes`/`protected_tables` naming the two columns | row transport and the guard's column list | **Stay** while the column exists (arc J's list) |
| `followup_run/admission.SYSTEM_AXES` `"difficulty"` | an axis name declared incidental in a follow-up's manipulation contract | **Stays**: the contract is stored on the item and hashed into the manipulation audit's content id (`causal_probe_coherence.audit_manipulation_contract`), so removing it would move both at a fixed input. Inert: no audit compares the axis |

### The one permanent reader

`vault/hashes.py` `practice_item_hash` hashes `difficulty` as stored. It is labelled a **frozen hash input** in the
code: dropping the key would move every stored item's hash, labelled or not (an unlabelled item hashes
`"difficulty": null`, as it always did, so a new item hashes as an unlabelled one always did).
`tests/test_label_writers_stopped.py` pins `pi_opening_direction_from_a` on the head fixture (`difficulty: 0.22`,
`llm_estimate`) at `cbb79459…`, shows the hash moves without the value, and that a whole-item dump (A9, A19) still
carries both fields. (The fixture's stored `practice_item_state.content_hash` hashes the text before the fixture was
sanitized, so it is not this value: none of the fixture's five stored hashes matches today's YAML.)

### DTOs and displays

| Site | Fate |
|---|---|
| sidecar `serializers.practice_item_detail` `difficulty`, `learning_object_detail` `difficulty_prior` | **Gone** |
| sidecar `facets.get_facet_mastery` (practice items' `difficulty`), `knowledge_map.get_knowledge_map` (points' `difficulty`) | **Gone** |
| sidecar `serializers.practice_item_state_dto` `difficulty` | **Stays**: FSRS D |
| `apps/learnloop-tauri/src/api/dto.ts`: `FacetMasteryPracticeItem`, `KnowledgeMapPoint`, `PracticeItemDetail`, `ToolPracticeItemDto`, `LearningObjectDetail.difficultyPrior`, `ReaderExerciseImportedItem` | **Gone** (`ToolPracticeItemDto`'s was already never sent: H5 removed it from the agent's practice view). `PracticeItemStateDto.difficulty` stays (FSRS D) |
| `InspectorOverlay` item row `difficulty` and LO row `difficulty_prior` | **Gone** |
| `KnowledgeMapScreen` point detail's `difficulty` stat | **Gone** |
| `TodayScreen` mastery row's `difficulty` value (and the spacer that pushed it right) | **Gone** |
| `reader/NotesRail` exercise import's `difficulty` pill | **Gone** |
| terminal app `tui/screens/practice.py` scalar bar (`_difficulty`, H1-1's crossing) | **Gone**; the line reads `mastery … facets …` |
| phone page (`src/learnloop_mobile`, `apps/learnloop-mobile`), MCP server, CLI | showed no label; nothing to do |
| `field/probability_states.item_view` (the V1 payload's `difficulty_prior`), `field/outcomes` historical features, `field/success_head` and its coverage | **Untouched**: H3-R11, the owner's choice |
| `adaptive_difficulty/forecasters._features` `difficulty_source` into the field comparator's `ItemFeatures` | **Untouched**: the comparator's input set is H3-R11's (moving it would change the challenger's recorded forecasts) |

No screen needed a redesign: each removal took out one row, stat or pill and left its neighbours as they were.
**For the UX list:** the inspector's item block now goes from the intent control straight to the FSRS section; the
knowledge map's Belief section has three stats; Today's "Mastery estimate" row ends at the ± value; the Reader's
import card has the capability and span pills only.

### What stays until the version floor passes mvp-0.71 (owner's call, Q10)

Below H3's tag (mvp-0.71) the predecessor path still reads the label, so these stay readable and are not retired:
the model fields (`PracticeItem.difficulty`, `.difficulty_source`, `LearningObject.difficulty_prior`,
`.difficulty_source`), `learner.mastery.item_irt_params`'s label branch, the EB code (`update_item_difficulty`, the
`item_parameter_state` reads at the three sites), the config fields `difficulty_from_prior`,
`difficulty_prior_scale`, `difficulty_default`, `eb_difficulty_enabled`, `b_prior_variance`, `b_learning_rate_scale`,
`b_max_step`, `b_var_min`, and the kill switch `mastery.irt.difficulty_from_prior`. AD's `_z_llm` and
`_historical_signals` read the label below mvp-0.83; the exam pool's stratum below mvp-0.84. The floor did not move.
`pf_candidates.difficulty` and `item_parameter_state` stay (arc J's drop list, owner approval).

## Part 1: `z_panel` from the rates (H5-2)

`serve_inputs._z_panel` read the item's `difficulty_source == "solver_panel"` first and returned `not_solver_panel`
without it. It now reads the published candidate's `panel_json` first: with both rates the signal is available
whatever the marker. Two cases keep their reasons exactly:

- an item whose `difficulty_source` names another source (only a later edit of an existing item can do that) stays
  `not_solver_panel`, as it was served;
- an item with no marker and no rated panel (every non-PF item, and a PF item published without rates, the source
  anchored path) stays `not_solver_panel`, so its frozen row's bytes are as before.

**Why this is the same at a fixed input for every existing item:** since the first PF version that wrote rates
(`326313e010`), `parent_rate` is written into `panel_json` in the same loop that sets the candidate's value, and the
marker was written exactly when that value was not None. So a published candidate has both rates if and only if its
item carries the marker (`b6731f0754`, the first version, wrote neither rate, so its items read `no_panel_rates`
under both rules).

**The proof** (`tests/test_ad_z_panel_rates.py`, through the public `signal_vector` in an AD operation, on items the
real PF pipeline publishes with fakes): the rule before is written out in the test, and for every published item at
a serve after and before publication the marked item (as the old publisher wrote it), the unlabelled item (as it is
written now) and the item as stored all read the old rule's value, availability, receipt and reason. The second test
covers the authored parent (`not_solver_panel`), an item edited to `llm_estimate` (`not_solver_panel`) and a
candidate published without rates (`not_solver_panel` unmarked, `no_panel_rates` marked), each against the old
rule. **Fail-first:** against the base `_z_panel` the first test fails (the unlabelled item read
`not_solver_panel`); the second passes on both.

AD's stored state does not move: replay never computes `z_panel` (it reads frozen rows), the frozen rows' bytes are
the same for every item the old writer produced, and the new value is only ever frozen for a new PF item.

The field's success-head `+difficulty` arm also keys on the marker (`field/success_head.py`). It is the field
comparator's, H3-R11's territory, and at the label retirement's tag its `b` is the seam's 0 for every item, so it
carries no item information either way; new PF items simply fall outside it. Ledger **H6-1** (owner, with H3-R11).

## Part 2: writers stop

As listed above. Tests: `tests/test_label_writers_stopped.py` (the frozen hash pin; a stored proposal carrying a
label applies without one), `tests/test_pf_generation.py` (published PF items carry no label; the parent's zero rate
is recorded beside the variant's; the proposer contract carries no label), `tests/test_measurement_corrections.py`
(the corrected item does not copy the source's label). **Fail-first:** with the four writer sources at the base, five
of these fail (the proposal, the correction, and three PF tests).

The golden path fixture and the recall calibration harness build fresh synthetic vaults pinned at old tags (mvp-0.8,
mvp-0.6), where mastery still maps the label to the item's `b`. Without the label their item's `b` is
`difficulty_default` (0.0; it was 0.5 from 0.6, and 0.25 from 0.55). No existing vault is touched (each harness builds
its own vault), and their tests pass unchanged (`test_golden_path_fixture.py`, `test_recall_calibration.py` and the
seven other files that build the golden path vault): the calibration's severity and error bands hold, and no test
asserts a `b`-dependent number of the demo vault. This is a change in what the two harnesses compute, said here for
the reviewer.

## Part 3: DTOs and displays go

As listed above. The H1-1 strict xfail becomes `test_the_terminal_practice_line_shows_no_difficulty_scalar` (with the
item label absent, LO prior 0.2 and FSRS D 9, the line shows neither). Five vitest fixtures drop the key
(`InspectorOverlay.phase4`, `SourceOffers`, `ExerciseSheet`, `TransparencyStrip`, `sideBySideIntent`); no vitest
assertion read the value.

## Part 4: dead config (H4-1, H5-1)

`adaptive_difficulty.priors` (read by nothing since mvp-0.83: the banks take the prior set from the tag) and
`[practice_generation]` (`practice_success_band`, `probe_success_band`, `difficulty_floor`, `min_band_width`, the
inputs of the band H5 deleted) leave the models and go into `RETIRED_FIELDS` with their defaults. The section lost its
last field and goes whole (as `[locks]` did). `_coerce` now returns the JSON dump of a remembered value, so a tuple
band reads back as the list its old dump held; every other retired type (bool, float, str, a Literal, None) dumps as
itself, so no earlier entry's value changes. A vault that still sets the keys loads; only an identity dump shows them
(`test_the_difficulty_labels_retired_config_still_loads_and_only_an_identity_dump_shows_it`).

**Identity pins:** none moved (`tests/test_identity_pins.py`, both recorded config digests in
`test_retired_config_identities.py`, the predictor version hashes, the embedding-compare report name).

## Part 5: H4-2, H4-3, H5-3, `SYSTEM_AXES`

- **H4-2.** `replay.load_events` with no `settings` now uses the default settings with the vault's own
  `label_signal` (nothing else from the config, so the events are otherwise as before). The scoring pass
  (`scoring.score_rows`), `history_resolve` (`resolve`, `resolve_curves`) and the report's dry run
  (`learnloop ad report --dry-run`) are the callers without settings. **Nothing stored moves:** the test runs the
  scoring rows and the resolved curves through the old call (default settings, label read) and the new one on a vault
  served at the tag: equal. Below the tag the call is the predecessor's. At the tag the old call still rebuilt the
  label for `pi_eig_hard`'s repeat (the historical path; no frozen row of a vault served at the tag holds a value).
- **H4-3.** The born-at-tag vault and an upgraded copy of the vault served below it are compared directly: the
  settings key, the state hash, and every traced update's prediction row (the mixture before the answer, per point;
  attempt ids aside). Receipts each vault recorded stay outside the equality. A mutation making the upgraded replay
  read its frozen `z_llm` leaves both equal: the label-free banks have no coordinate for it, which is what the
  comparison shows.
- **H5-3.** The commissioned request now says "Both members must be close to each other in difficulty", the pair
  rule's wording. Its own writer's version, `CONTRAST_PAIR_VERSION`, is `contrast_pair_v2` (it versions the request
  queue, the verdict and the order reports; nothing stores or compares it). The request reaches authoring prompts
  only inside a target's `contrast_pair_requests`, so a checkpoint keyed on a rendered prompt that carried a request
  is not reused (that is the key's own rule); no prompt template changed, so no prompt version was bumped, and no
  pin or golden carried the text.
- **`SYSTEM_AXES`** keeps `"difficulty"` (above).

## Part 6: ratchets

`functions_over_200_lines` 70 → 69 and `comment_lines_naming_a_stage_artifact` 2351 → 2350, the two H5 took down,
lowered by hand (verified: the measures give 69 and 2350 at this tip; this step leaves both where H5 put them). No
number rose. Per-file numbers that drifted on the base (`attempts/attempts.py` 5985 → 5965) and `golden_json_lines`
(322957 → 322324, not this step's) are left for the arc close.

## Pins and goldens moved

- **`tests/goldens/effective_defaults.toml`** (its own `--write`): five lines leave (`adaptive_difficulty.priors`,
  the four `practice_generation.*`). No other line moved. This golden is the plain effective config, not an identity.
- **`tests/fixtures/diagnosis_journey_golden.json`** (its own writer, `DIAGNOSIS_JOURNEY_WRITE_GOLDEN=1`, two cases):
  `decision_state.versions.config`, the router decision state's provenance hash of the plain config dump, in
  `fg1_wait` and `fg1_refused_before_authoring`. Provenance compared by nothing (`config/retired.py`'s rule: a
  receipt's config hash dumps the live model). Nothing else in the golden moved.
- **Structure ratchets:** the two numbers above.
- **Identity pins, CLI surface:** unchanged.

## Assertions changed, and why

- `test_pf_generation.py`: published PF items carry no label (were `solver_panel` with a value in `[0.02, 0.98]`);
  the generator path's items too; the unparseable-reference test checks the parent's zero rate beside the variant's
  and no label (was `difficulty_basis == "batch_mean"` and the parent's 0.4); `panel_difficulty`'s unit test is
  deleted with the function (its remaining assertion, no self-labelled difficulty in the proposer contract, stays as
  its own test).
- `test_difficulty_kinds_apart.py`: the strict xfail (H1-1) becomes a passing display test; the table loses the
  writers and DTOs that went (PF generation and publish, golden path, recall calibration, exercise authoring, facets,
  knowledge map, the item and LO detail serializers, the terminal app) and gains two key-name sites (patches,
  measurement corrections); the `SYSTEM_AXES` reason says why it is frozen.
- `test_retired_config_identities.py::_pre_arc_c_shape`: the hand-written old shape names the five retired fields,
  as it names every earlier retirement.
- `test_ad_label_signal_retired.py::test_a_vault_born_at_the_tag_replays_as_an_upgraded_one`: compares the two
  vaults (H4-3).
- `test_measurement_corrections.py`: the corrected item has no label; the source keeps its own.
- `test_exercise_authoring.py`: the import summary no longer names `difficulty` (was `None`).
- Vitest fixtures: the removed key.

## The targeted gate

- **The affected set by import** against the branch point `6f101982f8` (`scripts/affected_tests.py --base`, 1,590
  files), sixteen chunks of 100 at `-n 4` behind the suite lock with `-m "not arc_close"`: 34,168 passed, 1 failed,
  106 skipped, 6 xfailed. The failure was `test_exercise_authoring.py::test_import_writes_verbatim_anchored_item_with_full_contract`,
  which still read the import summary's `"difficulty"` key (Part 3 removed it); its assertion now says the summary
  does not name the field.
- Every test file added or edited, with the identity pins, retired-config identities, architecture, test layout,
  effective defaults, CLI surface and structure ratchets: 600 passed.
- `ruff check` clean; `lint-imports --no-cache` 56 kept, 0 broken; the two gates collect every test once (36,835:
  landing 36,769, arc close 66).
- Desktop: `npm run typecheck` clean; the 25 vitest files that render or mock the changed screens and DTOs
  (`--maxWorkers=4`): 196 passed; `npm run frontend:build` built.
- The vault references: regenerated in `03647c0be8` (the `[practice_generation]` section note removed by hand: the
  generator counts one note per section and keeps a stale one), a second run changes nothing; the two hand-written
  leaf counts corrected in `f547eb0486`. The four validators pass.

## Not verified

- The owner's vaults (nothing here reads or rewrites stored state; no owner-copy run was needed).
- The whole landing gate, the arc-close gate and the durability lane.
- The desktop app and the terminal app were not launched (no GUI); the frontend checks are typecheck, the affected
  vitest files and the production build.
- `cargo check`: no Rust changed.
- A live PF generation through a real model (fakes only).
