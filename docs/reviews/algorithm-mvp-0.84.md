# mvp-0.84: exam pools, filters, authoring and copies read no difficulty label (arc H, H5)

> **To reproduce:** measurement scripts this record runs (among `scripts/difficulty_four_way.py`, `difficulty_receipt_coverage.py`, `label_retirement_counts.py` and `exam_pool_strata_compare.py`) left the tip with the second version floor; check out the git tag `pre-floor-mvp-0.84` to run them.

Branch `refactor/h5-label-readers`, from H4's tip `1a057db1cf` (mvp-0.83, migration head 280). The design is
[refactor-h3-h6-design.md](refactor-h3-h6-design.md) §5, §7 and §11 (Q13 to Q15). The owner said "Go ahead with
H4-H6" on Dec 3 and took the design's recommendations; this branch builds H5 only. Everything here was measured on
synthetic vaults; the owner's copies are the orchestrator's (the procedure is below).

| Commit | What |
|---|---|
| `1745228bd8` | The tag and the exam pools; the owner-copy comparison script; its tests and the fail-first tests |
| `53d809041d` | The practice index's label filters removed from the retrieval, the agent tool and the RPC |
| `c8a21b8048` | Authoring: prompts (versions bumped), result and proposal schemas, the label gates deleted |
| `4120e581d5` | The copies of the label stop |
| `4350f669f6` | Chain-tail pins shifted; identity pins and goldens regenerated |
| `5763249a56` | What the affected set found: three request/row digests, one fake, the comparison script attaching read-only |
| this commit | This record, the status row, ledger H5-1 and H5-2 |
| next | The vault's generated references |

The tag is one constant (`EXAM_STRATA_RETIRED_ALGORITHM_VERSION`), its chain entry, its set and predicate
(`exam_strata_retired`), one upgrade row (`Link(mvp-0.84, idempotent_projection)`) and one test row. No migration,
no config key, no kill switch, no constant chosen and no new tie-break rule: the stratum term leaves the sort key
and the existing rules decide.

## Every reader and copier of the label found today, and its fate

Found by the AST guard's rule (`tests/test_difficulty_kinds_apart.py`: attribute, subscript, `get`, `getattr`,
string constants and SQL naming `difficulty`/`difficulty_prior`, and the seam's callers), widened by `git grep` for
`difficulty_source`, `llm_estimate`, `difficulty_stratum`, `min_difficulty`/`max_difficulty`,
`recommended_difficulty_band`, `difficulty_prior_scale` and the band config keys, and by reading every prompt
that names `difficulty`. FSRS's D (`practice_item_state.difficulty`, `activity_card_state.difficulty`,
`family_memory_state.difficulty`) and AD's own quantities are not the label and are untouched.

| Site | What it did | Fate |
|---|---|---|
| `goals/exam_pool.py` `_difficulty_stratum`, `_select`, the rows and the report | ties preferred an unrepresented label stratum; rows recorded it | **H5, tagged:** below mvp-0.84 unchanged; at it no stratum is read or written (`difficulty_stratum` NULL), the report counts recorded strata only |
| `practice_index/retrieval.py` `PracticeConstraints.min_difficulty`/`max_difficulty` | exact filters on the label | **H5:** removed; the receipt (`constraints_json`) loses the two keys |
| `practice_index/tool.py` `FindPracticeArguments`, `learnloop_sidecar/handlers/practice_index.py` `FindPracticeInput` | the agent tool's and the RPC's parameters | **H5:** removed; a request naming one is refused by name (extra fields forbidden). No frontend sent them; no CLI parameter names them |
| `content/proposals/ai_contracts.py` `_DIFFICULTY_GUIDANCE` (shared authoring prompt, canonical ingest) | asked for `difficulty`, `difficulty_prior` and `difficulty_source="llm_estimate"` | **H5:** deleted; versions bumped |
| `PracticeItemPatchPayload.difficulty`, `.difficulty_source`; `LearningObjectPatchPayload.difficulty_prior`, `.difficulty_source` | the proposal schema's label fields | **H5:** removed (Q14) |
| `content/authoring/ai_contracts.py` `ExerciseAuthoredItem.difficulty`, prompt rule 6 | the Reader exercise import asked for a label | **H5:** removed; version bumped |
| `content/authoring/exercise_authoring.py` (clamp and write of the model's label, `llm_estimate`) | writer of the model's label | **H5, forced by the schema:** gone. The import summary keeps `"difficulty": None` until H6 removes the DTO (`ReaderExerciseImportedItem.difficulty`) |
| `content/authoring/practice_generation.py` target `recommended_difficulty_band` (expansion and diagnostic), `success_band_difficulty`, `_difficulty_for_success`, `_guard_degenerate_band`, `ability_logit`, `_ability_estimate` | inverted mastery into a band in label units through `difficulty_prior_scale` | **H5:** deleted; no target carries a band |
| `_BAND_LINES`, `_BAND_WAYPOINT_LINE`, `_contract`, `_difficulty_lines`, `_waypoint_line`, the cross-source lines | the band prompt ("calibrate difficulty to the band, set difficulty_source") | **H5:** every target states AD's generation contract (`CONTRACT_TEXT`, `WAYPOINT_CLAUSE`), commissioned or not |
| the diagnostic probe prompt | "Set difficulty within the band ... and difficulty_source" | **H5:** "Aim the probe at the learner's boundary (~50% expected success)"; no label asked |
| `_CONTRAST_PAIR_RULE` | "both members independently in the band" | **H5:** "close to each other in difficulty" |
| `_RungGate._check_difficulty_band` | flagged a declared label outside the band | **H5: deleted as vacuous** |
| `tutor/promotions.py` `_recommended_difficulty_band`, its prompt payload and its decision-feature record; `tutor/ai_contracts.py` rules 5 and 6 | the promotion band and "calibrate difficulty into the band" | **H5:** deleted; the mode ladder still reads `mastery_mean`; version bumped |
| `content/authoring/rung_variants.py` `audit_variant_direction` | easier/harder audited on the label too | **H5:** audited on the demand axes only (declared, held, traded) |
| `rung_variants._variant_instructions` | the source's label in the prompt; "calibrate to the band, set difficulty_source" | **H5:** gone; states `CONTRACT_TEXT` and `WAYPOINT_CLAUSE` |
| `rung_variants._variant_kind` | copied the label into the direction probe | **H5 (copy):** gone |
| `diagnosis/contrast_pairs.py` `judge_pair` band and within-pair gap; `ContrastPairGate(difficulty_band_by_lo)`; `authoring_gates.build_instrument_gates(difficulty_band_by_lo)`; `PAIR_BAND_TOLERANCE`, `MAX_WITHIN_PAIR_DIFFICULTY_GAP` (and their registry entries) | gate 1 of §3.A4 on declared labels | **H5: deleted as vacuous** |
| `contrast_pairs._payload_of` | copied the label into the gates' payload | **H5 (copy):** gone |
| `substrate/surface_mint.py` `_within_difficulty_bounds`, gate `difficulty_bounds` | declared label against card bounds; passed every candidate without a label | **H5: deleted as vacuous**; `MINT_GATE_POLICY_VERSION` `mint_gate_v2` |
| `ops/pf_generation.py` the selection judge's context (`_select`, `_resumable_job`, `_plan_resume`) | the panel-derived label shown to the judge | **H5:** gone; `SELECTION_PROMPT` `pf-selection-v2` |
| `ops/pf_generation.py` `_finalize_difficulty`, `_write`, `_candidate_from_row`; `ops/pf_publish.py` | panel offset onto the parent's label (`difficulty_prior_scale`), its transport and the `solver_panel` marker | **H6, split stopped here (ledger H5-2)** |
| `adaptive_difficulty/generation.py` `CONTRACT_TEXT` | asked for a `difficulty` estimate as AD's signal | **H5:** reworded, `ad_generation_contract_v2` (unused version string, bumped for the record) |
| `tutor/teach_back.py` (from a source item; LO-wide) | copied the source's label, else 0.6 `author`; LO-wide 0.6 `author` | **H5 (copy):** no label written |
| `diagnosis/probe_remint.py` | copied the label and its source | **H5 (copy):** gone |
| `instructional/tools.py` `_practice_view`; `teacher/actions.py` `find` | the label in the agents' practice view | **H5 (copy):** gone |
| `diagnosis/causal_probe_coherence.py` `_item_diff` | a label axis in the manipulation audit's diff | **H5:** gone (a candidate without a label from a labelled source read as an undeclared change; see the diagnosis journey golden) |
| `cli/render.py` diagnostic plan's `band=` | printed the band | **H5:** gone |
| `curriculum/depth_rungs.py` docstring | "the band calibrates difficulty within the rung" | reworded |
| `vault/hashes.py`; `vault/writer.py`; `db/stores/pf.py` | frozen hash input; order and transport lists | stay (H6's design) |
| `exercise_authoring` summary; sidecar `serializers`, `facets`, `knowledge_map`; the frontend DTOs and screens; the terminal app's bar (H1-1) | display | **H6** |
| `curriculum/golden_path_fixture.py`, `learner/recall_calibration.py`, `pf_publish` | writers of a new item's label | **H6** |
| `followup_run/admission.py` `SYSTEM_AXES` "difficulty" | declares the label axis incidental on a generated follow-up | stays: inert now that no audit compares the axis (H6 can drop it with the writers) |
| `field/*`, `learner/mastery.py`, `attempts.py`, the seam callers, AD's `replay`/`serve_inputs` | the seam and AD below their tags | untouched (H3, H4) |
| config `practice_generation.practice_success_band`, `probe_success_band`, `difficulty_floor`, `min_band_width` | the band's inputs | **read by nothing from this branch (ledger H5-1); removed with H6's config removals** |

`tests/test_difficulty_kinds_apart.py` is updated to the sites above (14 modules leave the audit; the exam pool's
reason says "below the exam strata retirement only"; exercise authoring, rung variants and PF keep the entries
that remain, with their reasons).

### Gates deleted as vacuous, and gates kept

A gate was deleted when its only input was a declared label: with no prompt asking for one, a new item carries
none, and each of these then passed everything (the rung gate's band check and the pair gate returned early or
compared nothing; the mint bound returned True on `None`). Kept: everything that protects the learner another way
or checks structure: the rung gate's capability and task-feature bounds, the pair gate's differing component and
answer skeleton (structure, not values), the persona gate, the mint gates for leakage, novelty, card contract,
answer key, rubric, task features, safety and the anchor comparison, the leakage gate, and the rung variant audit's
demand axes, held axes, checkpoint and trace comparisons. I told them apart by reading each gate's inputs: a gate
was deleted only if removing `difficulty` from every input left nothing for it to compare.

## What changes at the tag (the pools)

- **New reservations.** `_select`'s sort key drops the stratum term: ties go to a novel surface group (unseen among
  practiced items), then to a surface group not yet used in this reservation, then the item id. The rows record
  `difficulty_stratum = NULL`; the report's `strata` is `{}` for a new pool.
- **Recorded reservations** keep their stratum as written. A standing pool's idempotent report counts the strata its
  rows recorded and skips a row with none (below the tag every row recorded one, `unknown` included, so below the
  tag the report is byte-for-byte the predecessor's).
- **Below the tag** the predecessor runs unchanged. The upgrade is `idempotent_projection`: nothing stored is
  rewritten or re-derived.

## Fail-first evidence (the pool gate, both directions)

`tests/test_exam_pool_strata_retired.py` (7 tests) builds a basic vault with three never-attempted items (labels
0.1, 0.2, 0.9 with their own surface groups) beside the basic item (0.55, no group), goal exam size 3:

- below the tag the pool is `[a, c, svd]` (low, high, mid), rows carry the strata;
- at the tag the pool is `[a, b, c]`, rows carry NULL, the report `{}`;
- a pool reserved below the tag and upgraded keeps its rows and its report; released and reserved again it is the
  tag's;
- the comparison script on the same vault (three tests).

With the predicate forced to the predecessor (`stratify = True`) three tests fail; forced to the successor
(`stratify = False`) three others fail. Both runs were against the branch's first commit with only that line
changed, then restored.

## The proof on the synthetic vault

`scripts/exam_pool_strata_compare.py` on the same vault (the test above): one active goal, 4 candidates, both arms
size 3; with strata `{high: 1, low: 1, mid: 1}`, without `{high: 1, low: 2}`, 2 items shared, the pools differ.
The two arms are exactly what `reserve_exam_pool` reserves below the tag and at it.

## Prompts bumped and schemas changed (the landing note)

Prompt versions:

| Constant | Before | After |
|---|---|---|
| `AUTHORING_PROMPT_VERSION` | `mvp-0.10-criteria-by-fact-v2` | `mvp-0.11-criteria-by-fact-v2-no-label` |
| `DIAGNOSTIC_AUTHORING_PROMPT_VERSION` | `mvp-0.6-diagnostic-authoring-criteria-by-fact-v2` | `mvp-0.7-diagnostic-authoring-criteria-by-fact-v2-no-label` |
| `PRACTICE_GENERATION_PROMPT_VERSION` | `mvp-1.4-criteria-by-fact-v2` | `mvp-1.5-criteria-by-fact-v2-no-label` |
| `CANONICAL_INGEST_PROMPT_VERSION` | `mvp-0.7-criteria-by-fact-v2` | `mvp-0.8-criteria-by-fact-v2-no-label` |
| `EXERCISE_AUTHORING_PROMPT_VERSION` | `mvp-0.4-figure-roles-criteria-by-fact-v2` | `mvp-0.5-figure-roles-criteria-by-fact-v2-no-label` |
| `TUTOR_PROMOTION_PROMPT_VERSION` | `mvp-0.2-constructed-response-and-keyed-misconceptions` | `mvp-0.3-constructed-response-and-keyed-misconceptions-no-label` |
| `pf_contracts.SELECTION_PROMPT` | `pf-selection-v1` | `pf-selection-v2` |
| `generation.CONTRACT_VERSION` (AD) | `ad_generation_contract_v1` | `ad_generation_contract_v2` |
| `surface_mint.MINT_GATE_POLICY_VERSION` (a gate policy, not a prompt) | `mint_gate_v1` | `mint_gate_v2` |

The `criteria-by-fact-v2` marker stays in each authoring version: the method rule's tests read it. The rung
variant, practice expansion, cross-source and diagnostic prompts are carried by the authoring and practice
generation versions.

Schemas changed: `PracticeItemPatchPayload` (−`difficulty`, −`difficulty_source`), `LearningObjectPatchPayload`
(−`difficulty_prior`, −`difficulty_source`), hence `AuthoringProposal`; `ExerciseAuthoredItem` (−`difficulty`), hence
`ExerciseAuthoring`; the agent tool `FindPracticeArguments` and the RPC `FindPracticeInput` (−`min_difficulty`,
−`max_difficulty`). **Checkpoints of an in-flight generation are not reused:** their keys hash the rendered prompt
and the result schema (A20, K2.1a, `section_questions`), so a generation interrupted before this lands repays its
call once. A continuation cursor of a practice search issued before the change no longer binds (its constraints key
moved). Pending proposals already stored keep their payloads; they are applied from the stored dict, not
re-validated, so a stored label still reaches the item YAML through the writer (H6).

`CONTRAST_PAIR_VERSION` was not bumped (judgment call): it versions three report shapes of the module (the request
queue, the verdict, the order analysis); the verdict loses its `difficulty_band`/`difficulties`/`difficulty_gap`
detail keys and two refusal reasons, and nothing compares a recorded verdict by version.

## Pins and goldens moved

- **Identity pins** (`--write`): the nine that hash the vault's tag (`A1-A4.manifest_hash.init`, `C3.boundary.init`,
  `C3.boundary_offer.init`, `C3b.chooser`, `C3b.chooser_offer`, `C3b.start_key`, `C3b.start_key_offer`, `C5.init`,
  `C6.init`); `A13.prompt` (the canonical ingest prompt's version and text); `A20.schema.AuthoringProposal`;
  `K2.1a.window_key` and `section_questions.answer` (they key on the rendered authoring prompt and schema).
- **Effective defaults:** the tag line.
- **`grade_application/history`:** the input captures hash the tag; ulid placeholders renumber around them.
- **`diagnosis_journey_golden`:** the tag; the recorded `AuthoringProposal` schema and its hash; the promotion's
  decision features without the band; the manipulation audit without its label axis (`before 0.5, after null`),
  so its content id moves.
- **`placement_stored_misses`:** the tag.
- **CLI surface:** `upgrade --to`'s default, by hand.
- **`test_section_question_parts`** (the one-topic request) and **`test_part_read_request`** (the finish and
  part-read requests): their request digests move with the authoring prompt's version and text.
- **`test_followup_authoring_retry`:** its rows digest moves because the candidate's `manipulation_audit_id` is
  the content id of an audit whose structural diff no longer has the label axis. Checked: with the axis restored
  the old digest returns.
- **`tests/goldens/synthesis_tail/*`:** unchanged (they record item YAML, which keeps the fields, and proposal
  payloads that carried none).
- **Chain-tail tests:** 47 files shifted by a script, one multi-line tuple by hand.

## Assertions changed, and why

- `test_exam_pool.py::test_reservation_covers_scope_facets_and_strata` runs at the tag before: its subject is the
  predecessor's stratified tie.
- `test_practice_proposal_caller_columns.py`: the stored constraints lose the two keys.
- `test_practice_index_adapters.py`: the filter is refused by name (`ValidationError`), not by range; a service
  refusal (`facetMatch`) keeps the `SidecarError` path covered; a new test checks the tool schema.
- `test_exercise_authoring.py`: the imported item has no label (was 0.6 `llm_estimate` from the fake model); a
  new test checks the schema refuses one.
- `test_cli_generate_practice.py`: the diagnostic target has no band (was `[0.46, 0.54]`); the fake response drops
  its label.
- `test_ad2_serving.py`, `test_ad23_fix_r8.py`, `test_ad23_contract.py`: below AD (or with the predicate
  unavailable) the target and prompt are told apart from the commissioned ones by the commission and the
  incumbent's mastery, not by the band or the contract text, which every prompt now states.
- `test_causal_attribution_p0.py`: the direction audit still flags the span moving against the direction both
  ways, and no longer flags the labels.
- `test_contrast_pairs.py`: the two band tests are replaced by one showing labels far apart or absent decide
  nothing; the band arguments go.
- `test_probe_remint.py`: the copy has no label.
- `tests/test_difficulty_band_guards.py`: deleted with the band math it tested.
- Test fakes that answered with a label (`exercise_authoring_helpers`, `part_read_helpers`,
  `section_question_parts_helpers`, `test_cli_generate_practice`, `test_doctor`) no longer send one: the schemas
  refuse it.

## The owner-copy procedure (for the orchestrator; read-only on backup-API copies; counts only into tracked files)

Per vault, through the scratch wrapper (`env -i`, scratch `HOME`, `CODEX_HOME`, `LEARNLOOP_CONFIG_DIR`, `TMPDIR`), from
the repository root at this tip. `$BACKUP` is a backup of the vault at `mvp-0.83`; `$WORK` and `$PRIVATE` are outside
every checkout and every live vault.

```sh
# 0. Two copies (backup API), and the original's hash.
uv run python -c "import sys; from pathlib import Path; from learnloop.db.copies import copy_tree_with_databases as c; \
  [c(Path(sys.argv[1]), Path(d)) for d in sys.argv[2:]]" "$BACKUP" "$WORK/a" "$WORK/b"
sha256sum "$BACKUP"/state.sqlite > "$PRIVATE/original.sha256"

# 1. Copy a (mvp-0.83): the pools each active goal would get with and without strata (Q13's check), and the
#    standing pools by stratum.
uv run python scripts/exam_pool_strata_compare.py "$WORK/a" --out "$PRIVATE/pools_a.json"
uv run python scripts/difficulty_receipt_coverage.py "$WORK/a" --out "$PRIVATE/coverage_a.json"

# 2. Copy b: the upgrade, the doctor, a shadow rebuild twice, the comparison again.
uv run learnloop upgrade --vault "$WORK/b" --to mvp-0.84
uv run learnloop doctor --vault "$WORK/b"
uv run learnloop rebuild --shadow --json --vault "$WORK/b" > "$PRIVATE/shadow_b1.json"
uv run learnloop rebuild --shadow --json --vault "$WORK/b" > "$PRIVATE/shadow_b2.json"
uv run python scripts/exam_pool_strata_compare.py "$WORK/b" --out "$PRIVATE/pools_b.json"
sha256sum -c "$PRIVATE/original.sha256"
```

**What to report, counts only:**

1. From `pools_a.json`: `active_goals`, `goals_differing`, `by_stratum` for both arms, and per goal `requested`,
   `candidates`, `standing_pool`, both arms' `size` and `by_stratum`, `shared`. Q13's condition: if the arm without
   strata loses the spread the arm with them had (fewer strata represented in most goals), say so before landing.
2. From `coverage_a.json`: `exam_pools` (standing pools by recorded stratum).
3. From copy b: the upgrade's result, the doctor's issue counts by code, `exam_pool_items` rows by
   `difficulty_stratum` (identical to copy a: nothing rewritten), `shadow_b1` and `shadow_b2` digests equal and
   `schedule` 0, integrity and foreign-key violations, `pools_b.json` equal to `pools_a.json` apart from
   `algorithm_version`, and the original's `sha256sum -c` line.

## The targeted gate

- **The affected set by import** against `1a057db1cf` (`scripts/affected_tests.py --files` over every changed path
  but the deleted test file: 1,593 files), sixteen chunks of 100 at `-n 4` behind the suite lock with
  `-m "not arc_close"`: 34,028 passed, 5 failed, 117 skipped, 7 xfailed. The five (one guard, one fake, three
  digests) are fixed in `5763249a56`; those files and the strata tests then: 66 passed, 1 skipped.
- Before it, the files the source changes reach by name (84 files) and the chain-tail and golden set (61 files,
  with the pins, retired-config identities, architecture, test layout, effective defaults, CLI surface, structure
  ratchets and upgrades): all passing after the fixes above.
- `ruff check` clean; `lint-imports --no-cache` 56 kept, 0 broken; the two gates collect every test once (36,828:
  landing 36,762, arc close 66). The structure ratchet passes with no number raised. Its `--write`
  would lower `functions_over_200_lines` (70 to 69) and `comment_lines_naming_a_stage_artifact` (2351 to 2350), but
  it also rewrites many per-file numbers that moved on the base before this branch and drops the golden's comments,
  so it was not run into the golden; the orchestrator can lower the two at landing.
- The vault references and their validators: after the references' commit (below).

## Not verified

- The owner's vaults (the procedure above is the orchestrator's).
- The whole landing gate, the arc-close gate and the durability lane.
- A live generation through a real model: every prompt change was checked through fakes and the rendered text.
- The desktop and phone frontends (they send neither filter; no frontend file changed, so no typecheck or vitest
  was run).

## Open

- **H5-1** (ledger): the band's config keys are read by nothing; H6 removes them with the other config fields.
- **H5-2** (ledger): the PF panel-to-label writer chain stays for H6. `_finalize_difficulty` still reads the
  parent's label and `difficulty_prior_scale`, and `_write`/`pf_publish` mark `difficulty_source = "solver_panel"`
  only when that value is not None. AD's `z_panel` and the field's solver-panel feature key on the marker, so
  stopping the value here would have silently dropped a measurement. H6 must key the marker on the panel's rates
  when it stops writing the value.
- `followup_run/admission.SYSTEM_AXES` still names `difficulty` as incidental: inert, for H6 with the writers.
- The Reader exercise import's summary keeps `"difficulty": None` until H6 removes the DTO.
