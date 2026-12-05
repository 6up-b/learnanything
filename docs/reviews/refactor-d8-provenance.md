# D8 provenance implementation work — incomplete

2026-12-03. Part 1 was developed from `bbecc8da7b36e86e635a01c3ac596d70f1bff151`; the orchestrator committed it
at `4ab79cae2bccd59aab38f8c2ce0bab2bba374844`, the unchanged tip for the part 2 continuation below.
The worker made no commits; the orchestrator owns staging and commits. This is **not a completed D8 landing**.
The six owner defaults are accepted. None was reopened or replaced by a switch.

Number reservation on this checkout: successor `mvp-0.82`; capture migration **280** (reserved as `mvp-0.80` and 279
until the merge that renumbered them).
The successor is not installed in the algorithm chain, upgrade table, or expected activation table.
Do not activate release from this work: the required production adapters are not implemented.

## What exists, by design section

| Design section | Built | Remaining |
|---|---|---|
| §1 F2/F3 | Named-fragment mismatch tests; nested legacy C4/cycle tests; predecessor provenance regressions retained | Actual successor gap job/retry and diagnosis interleaving tests; the original release xfails remain |
| §2.1 common boundary | `diagnosis/input_capture.py`: typed text/named fragments, renderer invoked on retained values inside a short fenced transaction, owner guard, exact request hash/UTF-8 size, parent reference, prior-read stamp checks | Production consumers must actually dispatch the returned bytes; final transport corrections/wrappers and full export selection need integration |
| §2.2 adapters | No serving producer was switched to the new operation | Inline/snapshot diagnosis, gap reader including Tier-1, prerequisite drafter, grade/regrade and joint/offline C4, deterministic copies/materialization |
| §2.3 storage | RAW_LEDGER capture, deterministic owner identity, both unique-key replacement guards, output reference columns, old-decoder fail-closed encoding, reference resolution and selection validation, AD DENIED classification, SQL-store registration | Successor-only refusal of *unbound* output; publication must pass real job ownership and capture references at every producer |
| §2.4 EP2 | Exact/missing payload comparison helper; hashes never assert retained bytes exist | Receipt/packet linkage, nested/corrected request and exported-file retrieval |
| §2.5 replay/history/fence | Named legacy decoder preserves original row evidence and contracts, marks missing names/revisions, inventories no-context attempts, idempotent per legacy owner. Insert fences on all five explicitly named tables. Rebuild validates explicit capture references before projection writes | Custom activation/receipt, doctor integration, fence inventory for additional producers, global no-raw-write successor enforcement |
| §3 activation | Not implemented | Constant/chain row, custom labelled-reconstruction-then-projection Activation, UPGRADES row and EXPECTED_ACTIVATIONS row, activation death/recovery matrix |
| §4 limits | No capture size cap or truncation; a 1,200-name case preserves all retained names | Measurements over large shared/transitive histories and competing writers |
| §5 verification | Storage, schema, named-fragment, cyclic legacy dependency, missing-input and predecessor live/rebuild tests; regression runs below | Full successor matrix, complete/partial/missing historical model receipts, source-copy shadow walk, numerical and chat comparisons across activation |

The task's six build steps are therefore: **1 partly; 2 not done; 3 partly; 4 partly; 5 partly; 6 partly**.
The storage work is inert with respect to the release policy; it is not a substitute for implementing the adapters.

## Decisions and limitations to read first

- Activation was not added because §6 step 7 requires a clean adapter inventory and verification before enabling release.
  This is unfinished implementation, not an alternative owner decision or a recording-only rollout.
- The dependency graph helper retains historical claims, explicit unknown C4 revisions and edges. Captured origins
  resolve their frozen references without reading current child grading heads. It is not yet the complete producer
  fragment inventory: source/item/question revision payloads and per-export reads still need adapter work.
- `capture_context` requires an ownership callback, but no existing job invokes it. A unit test passing that callback
  is not evidence that the production lease, retry checkpoint, or corrected transport request is bound correctly.
- Historical reconstruction is deliberately conservative and currently labels every old write incomplete; it does
  not inspect retained historical model receipts even when they might establish more. The complete/partial/missing
  receipt matrix remains required before claiming the historical policy is fully implemented.
- The output store can resolve references and keep old inline columns incomplete. Existing writers still call the
  predecessor path. `capture_only=True` is available but is not installed as the default chat provenance source.
- Missing *explicitly referenced* captures now fail rebuild before projection writes. Missing captures on outputs that
  never supplied a reference cannot yet be classified as mandatory successor gaps because the successor is not active.
- The no-raw-write guard in tests is explicit: seed a supported history through the live grade and diagnosis doors,
  snapshot `diagnosis_input_captures`, `text_write_provenance`, `attempt_diagnoses`, and `causal_hypotheses`, install
  SQL INSERT rejection triggers for those tables, then rebuild twice and compare every raw row. A separate corruption
  test removes a capture outside the normal immutable write doors and checks that rebuild reports live repair before
  any projection receipt is appended. This does **not** prove the exceptional missing-causal-interpretation branch
  cannot append raw rows; that successor rule and its matrix remain open.
- No numerical/no-behavior-change claim is made for the intended successor. The predecessor regression and identity
  results below are the limits of the evidence. New schema guards deliberately change stale/replacing writes.
- The migration head fixture was left untouched as instructed. Generated reference notes and CLAUDE.md were not edited.

## Producer inventory for completion

`record_text_write` is reached by `diagnosis/split/jobs.py`, `diagnosis/text_gaps/pipeline.py`,
`db/stores/content.py`, `db/stores/causal.py`, and `record_grading` in `db/stores/write_provenance.py`.
The late gap belief closure remains in `diagnosis/text_gaps/actions.py`; the reader is called from both
`pipeline.py` and `tier1.py`. The prerequisite draft already checkpoints its predecessor record but not a capture.
Diagnosis still calls `frozen_record` and `snapshot_record` in `split/diagnoser.py`; snapshot export freezes in
`split/snapshot.py`. Grade/regrade dispatches through the blind grading run and joint grading adapters;
`diagnosis/offline_review/runner.py` also dispatches both grading modes. Causal materialization's lazy callback
still reaches `_statement_provenance` when no identical hypothesis version exists. Tutor/workbench producer
coverage must stay incomplete until accounted for.

## Assertions and identities

No existing behavioral assertion or xfail was removed or weakened. The historical schema-diff tests now account for
`INPUT_CAPTURE_ADDED_OBJECTS` and `INPUT_CAPTURE_ALTERED_TABLES`; their previous expected delta stays the same after
subtracting this separately checked migration. `test_input_capture_migration.py` checks the new migration's exact
object set, its sole altered table, unchanged original provenance columns/bytes, empty capture ledger, foreign keys
and integrity. The fixture-dependent application-order assertion was deliberately not changed to accept a stale head.

`tests/test_architecture.py` registers the new SQL store. `tests/identity_pins_helpers.py` registers the new capture
identity; regeneration added exactly **one new pin** (`D8-input-capture.capture`). No existing pin, identity shape or effective default changed. The grading golden gained the two nullable
reference columns on its provenance rows; the original cells were checked byte-for-value unchanged. The new named-fragment safe-control test was strengthened to create
its topic from a capture-backed origin; an old complete bit alone cannot pass the legacy revision rule.

## Fail-first evidence

All pytest invocations use the same isolated environment and `python -m pytest -q -n 1 -p no:cacheprovider`.

| Explicit files / stage | Result before implementation |
|---|---|
| `tests/test_input_capture_store.py`, initial storage | `1 error in 0.86s`: missing `input_captures` module |
| Same file, output references/legacy union/rebuild validation | `3 failed, 8 passed in 1.94s`: unsupported `capture_id` argument |
| `tests/test_input_capture_context.py`, boundary | `1 error in 0.84s`: missing `diagnosis.input_capture` module |
| Store file, nested C4/cycle/missing child | `2 failed, 11 passed in 2.06s`: missing graph resolver |
| Store + context + identity, payload reporting | `3 failed, 391 passed in 17.78s`: missing payload reporter |
| Store, schema selection validation | `1 failed, 18 passed in 2.37s`: SQL accepted an unknown capture selection |
| `tests/test_input_capture_rebuild.py`, missing reference | `1 failed in 1.99s`: rebuild did not raise |
| `tests/test_ad23_migration.py tests/test_attempt_application_order_migration.py` | `2 failed, 7 passed in 4.25s`: unregistered schema delta and deliberately stale head fixture |

The first identity run after adding storage reported `1 failed, 380 passed in 18.18s`: the *new* identity site was
unregistered, not a moved pin. It was registered and only the new pin was added.
An intermediate name-control run reported `1 failed, 17 passed in 2.73s`: its legacy origin was correctly marked
unknown; the fixture now uses a captured origin and the completeness assertion remains unchanged.
An intermediate cross-migration run reported `8 failed, 77 passed in 47.73s`: four older schema-comparison helpers
had not yet excluded the newly altered provenance table; those exact delta registrations were then added.
A command accidentally named nonexistent `tests/test_wb3_migration.py`: `no tests ran in 0.77s` (exit 5).

## Commands and final validation

Every Python/tool command was prefixed by:

```sh
env -i PATH="$PWD/.venv/bin:$PATH" HOME="$PWD/.codex-scratch/home" CODEX_HOME="$PWD/.codex-scratch/codex" \
  LEARNLOOP_CONFIG_DIR="$PWD/.codex-scratch/cfg" LANG=C.UTF-8 TMPDIR="$PWD/.codex-scratch/tmp"
```

The scratch directories were created in the checkout. No `uv`, network, model service, GUI, socket command,
systemd-run, bubblewrap, git add, git commit, private config, owner vault, or other checkout was used.

Successful runs completed so far:

- `python -m pytest -q -n 1 -p no:cacheprovider tests/test_input_capture_store.py` — initial storage: `8 passed in 1.87s`.
- `python -m pytest -q -n 1 -p no:cacheprovider tests/test_input_capture_context.py tests/test_input_capture_store.py tests/test_table_roles.py tests/test_architecture.py tests/test_ad_protected_tables.py` — `45 passed in 36.64s`.
- `python -m pytest -q -n 1 -p no:cacheprovider tests/test_ad23_migration.py tests/test_input_capture_store.py tests/test_input_capture_context.py` — `29 passed in 5.07s`.
- `python -m pytest -q -n 1 -p no:cacheprovider tests/test_input_capture_rebuild.py tests/test_input_capture_migration.py tests/test_input_capture_context.py tests/test_input_capture_store.py tests/test_diagnosis_input_provenance.py` — `107 passed in 10.13s`.
- `python -m pytest -q -n 1 -p no:cacheprovider tests/test_input_capture_rebuild.py` — after adding the live/rebuild raw guards: `2 passed in 2.75s`.
- `python tests/test_identity_pins.py --write` — exit 0; diff contains one added capture pin, no changed old pins.
- Targeted `ruff check` over all new Python modules and the edited core/helper modules — `All checks passed!`.
- `git diff --check` — no whitespace errors.

Final combined verification:

```sh
python -m pytest -q -n 1 -p no:cacheprovider tests/test_ad1_migration.py tests/test_approach_maps_schema.py tests/test_help_assists_schema.py tests/test_library_asks_migration.py tests/test_input_capture_store.py tests/test_input_capture_context.py tests/test_input_capture_migration.py tests/test_input_capture_rebuild.py tests/test_table_roles.py tests/test_architecture.py tests/test_ad_protected_tables.py tests/test_identity_pins.py tests/test_effective_defaults_golden.py tests/test_joint_grading_builder.py tests/test_writer_fence.py tests/test_writer_fence_scopes.py
```

Result: `1 failed, 513 passed in 116.97s (0:01:56)`. The only failure was the grading golden's schema shape:
all thirteen provenance rows had acquired exactly the two NULL reference columns. Then, with the same isolated
environment plus `LEARNLOOP_WRITE_GOLDEN=1`, `python -m pytest -q -n 1 -p no:cacheprovider tests/test_joint_grading_builder.py`
returned `1 passed in 3.44s`. A separate Python comparison against `git show HEAD:tests/goldens/joint_grading_builder.json`
asserted equal table keys, unchanged non-provenance tables, equal row counts, every old provenance cell equal to
`current_row[:-2]`, and `current_row[-2:] == [None, None]`. Result:
`Golden proof: 13 provenance rows gained exactly two NULL columns; all original cells and other tables unchanged.`

The dependency-set ordering regression first returned `1 failed, 21 passed in 2.39s` for
`python -m pytest -q -n 1 -p no:cacheprovider tests/test_input_capture_store.py`. Nodes/edges are now canonical sets;
ordered fragments are not reordered. The final run after that correction and the golden update was:

```sh
python -m pytest -q -n 1 -p no:cacheprovider tests/test_input_capture_store.py tests/test_input_capture_context.py tests/test_input_capture_migration.py tests/test_input_capture_rebuild.py tests/test_identity_pins.py tests/test_effective_defaults_golden.py tests/test_joint_grading_builder.py tests/test_rebuild_orchestrator.py tests/test_architecture.py tests/test_diagnosis_input_provenance_landing.py::test_off_f2_a_belief_from_a_renamed_generated_topic_is_withheld tests/test_diagnosis_input_provenance_landing.py::test_on_f2_a_belief_from_a_renamed_generated_topic_is_withheld tests/test_diagnosis_input_provenance_landing.py::test_off_f3_a_summary_over_a_regraded_c4_history_attempt_is_withheld tests/test_diagnosis_input_provenance_landing.py::test_on_f3_a_summary_over_a_regraded_c4_history_attempt_is_withheld
```

Result: `6 failed, 429 passed, 2 xfailed in 40.77s`. All six failures are the deliberately stale head fixture,
refused by `UncoordinatedMigrationError` before replay runs. The affected `tests/test_rebuild_orchestrator.py` cases are:

- `test_live_rebuild_failure_preserves_all_published_state`
- `test_live_rebuild_completeness_failure_publishes_nothing`
- `test_content_recalibration_replay_cannot_lose_its_ingest_lease_midway`
- `test_umbrella_accounts_for_every_raw_attempt_and_records_one_receipt`
- `test_golden_projection_survives_one_umbrella_rebuild_exactly_and_stale_rows_clear`
- `test_same_version_full_rebuild_is_semantically_idempotent_on_golden_fixture`

They were not bypassed or rerun. The two xfails are the deliberately retained predecessor F2/F3 release defects.
The 429 passes include all new capture tests, identity/default checks, the updated grading golden, architecture,
and the rebuild tests that use fresh synthetic databases. No new test failure is being attributed to sockets.

`lint-imports --no-cache` returned `Contracts: 55 kept, 0 broken.` A final `ruff check` over every changed/new Python
file returned `All checks passed!`. These commands used the same isolated environment above.

## Not runnable here / not verified

- Rebuilding `fixtures/migration_head/state.sqlite` and generated reference notes is explicitly prohibited in this task.
  `tests/test_migrations.py::test_repository_carries_a_fixture_at_the_current_migration_head` therefore cannot pass;
  `tests/test_attempt_application_order_migration.py::test_it_adds_the_table_and_changes_nothing_else` was observed
  failing because its downgraded fixture also needs the new capture migration. Other tests assuming an already-current
  head fixture need the orchestrator's fixture rebuild before acceptance.
- Socket/browser/bubblewrap-dependent tests are not runnable here. The MCP transport cases in the landing suite are
  not used as evidence of the capture boundary. No owner-vault or live/paid-model acceptance work was attempted.
- The full successor upgrade/crash/recovery, historical receipt, regrade/causal-repair, transport-correction,
  snapshot/inline parity, actual gap retry/Tier-1/drafter reuse, and doctor matrix is **not implemented or verified**.
- No source-copy shadow acceptance walk or capture lock-latency/size distribution was run.
- No commit-level identity run exists because there were no commits; identity checks were run on the working tree.

## Files and logical changes

The final changed/new-file inventory is appended below. These are suggested review groups, not commits.

### Capture storage, references, fences and access classification

- `migrations/*_diagnosis_input_captures.sql` (new)
- `src/learnloop/adaptive_difficulty/column_classes.py` (modified)
- `src/learnloop/adaptive_difficulty/protected_tables.py` (modified)
- `src/learnloop/db/stores/input_captures.py` (new)
- `src/learnloop/db/stores/write_provenance.py` (modified)
- `src/learnloop/db/table_roles.py` (modified)
- `src/learnloop/db/writer_fence.py` (modified)

### Capture boundary and rebuild validation

- `src/learnloop/diagnosis/input_capture.py` (new)
- `src/learnloop/substrate/rebuild_orchestrator.py` (modified)

### Behavior, schema, identity and architecture tests

- `tests/goldens/identities.toml` (modified)
- `tests/goldens/joint_grading_builder.json` (modified)
- `tests/identity_pins_helpers.py` (modified)
- `tests/input_capture_migration_helpers.py` (new)
- `tests/test_architecture.py` (modified)
- `tests/test_input_capture_context.py` (new)
- `tests/test_input_capture_migration.py` (new)
- `tests/test_input_capture_rebuild.py` (new)
- `tests/test_input_capture_store.py` (new)

### Earlier migration diff registrations

- `tests/test_ad1_migration.py` (modified)
- `tests/test_ad23_migration.py` (modified)
- `tests/test_approach_maps_schema.py` (modified)
- `tests/test_help_assist_figures_migration.py` (modified)
- `tests/test_help_assist_work_md_migration.py` (modified)
- `tests/test_help_assists_schema.py` (modified)
- `tests/test_learner_claim_application_migration.py` (modified)
- `tests/test_learner_claim_superseded_migration.py` (modified)
- `tests/test_library_asks_migration.py` (modified)
- `tests/test_reader_ca2_fix_orchestrator.py` (modified)
- `tests/test_reader_rw3b_migration.py` (modified)
- `tests/test_reader_rw7a_migration.py` (modified)
- `tests/test_retrieval_spaces_migration.py` (modified)
- `tests/test_rw2d_receipts_migration.py` (modified)
- `tests/test_section_coverage_migration.py` (modified)
- `tests/test_t1_batch_origin_migration.py` (modified)

### Implementation record and defect ledger

- `docs/reviews/refactor-bug-ledger.md` (modified)
- `docs/reviews/refactor-d8-provenance.md` (new)

The migration filename is shown as a glob here so its allocated number is recorded only once in this document.

Additional unverified coverage: standalone grading/regrade, diagnosis-history/modes, and text-gap suites beyond the explicitly listed provenance/golden tests were not run.

## Existing upgrade-chain verification and handoff

With the isolated environment above:

```sh
python -m pytest -q -n 1 -p no:cacheprovider tests/test_upgrades.py
```

Result: `802 passed in 268.99s (0:04:28)`. This verifies the **existing** upgrade chain under the new schema/fences;
there is no D8 link in that chain yet. It is not evidence for the missing D8 activation.
Counts across commands overlap and must not be summed as unique tests.

The task's full implementation requirement was not fulfilled. Missing production integrations are implementation
work, not sandbox limitations. No approval is needed to continue them under the existing authorization. The
sandbox-specific unfinished work is the prohibited head-fixture/reference regeneration and tests requiring
sockets/browser/bubblewrap. No run was killed. The final tip remains the base above, with zero new commits.
Do not merge this as completed D8.

Scratch cleanup: the shell rejected a recursive force-delete command before executing it. Inspection showed all
five scratch directories were empty; `rmdir` removed those specific directories successfully. No permission
escalation or force-delete workaround was used.

## Part 2 continuation — prepared gap reader, not a completed landing

2026-12-03. Tip remains the committed part 1 identified at the top. No staging or commits were attempted.
The implementation stopped **within item 1**, after the stuck-answer reader/candidate slice and its worker
ownership checks. The rest of item 1 and items 2–6 remain implementation work; they are not blocked by the
sandbox. Do not install the successor based on these results.

### Built per requested item

| Item | Status | Built in this continuation | Remaining |
|---|---|---|---|
| 1. Producers | Partly | Prepared stuck-answer source/reader adapter, common capture before the reader call, exact operation-prompt comparison, checkpointed capture reference on both kind routes, candidate reference in the output transaction, job ownership checks and retained writer binding | Inline/snapshot diagnosis; grade/regrade and joint/offline C4; prerequisite drafter and its file publication; deterministic copies/materialization; full source/question/item revision inventory; physical transport corrections/wrappers and snapshot selection |
| 2. Successor/release | Not done | Reserved the single algorithm constant, using the allocation already recorded above | Chain entry, upgrade/test rows, capture-backed release and mandatory-output schema enforcement. The constant is deliberately absent from the chain; latest/defaults did not move |
| 3. Activation/history | Partly, inherited only | No additional implementation | Complete/partial/missing receipt certification matrix, original titles/replaced contracts/nested C4, custom reconstruction-then-projection activation and crash recovery. Part 1 still labels every historical write incomplete |
| 4. Integrity/rebuild | Partly, inherited only | Re-ran the existing explicit-reference rebuild guards | Doctor; detection of missing mandatory but unbound successor outputs; exceptional causal interpretation/raw-write branches; live repair workflow |
| 5. Payloads/EP2 | Partly, inherited only | No additional implementation | Dispatch/receipt/export linkage and EP2 packet reference. The helper remains insufficient: no second ledger was introduced |
| 6. Matrix | Partly | Real worker checkpoint/retry on both kind routes; reclaimed lease at two points; worker straddling a fence advance; cross-job capture rejection; capture-persistence failure; output transaction rollback and retry; predecessor guard/default/identity checks | Full design matrix, especially actual successor release, transport corrections, drafter reuse, F3 barriers/cycles, snapshot parity, activation/recovery, numerical/shadow acceptance and size/latency measurements |

### What the prepared adapter does

- `text_gaps/capture.py` delegates persistence/rendering to `capture_context`. The source takes the stuck-answer
  payload, original answer closure and expanded grading stamps in one read snapshot. The source's loaded topic
  names become `NamedFragment` values; rendering consumes those exact values. Item prompts, answer text and names
  retain their own source identities and value hashes. Unknown answer contracts get an explicit incomplete reason.
- `read_text` dispatches the returned operation prompt. `GapReading` serializes its capture id only when one exists,
  so old checkpoint JSON does not gain a null field. Both the ordinary chooser and Tier-1 use this function. A retry
  reuses the checkpoint's capture without calling `reading_record` or paying for another reading.
- Candidate insertion passes the reference into the existing text-write store. A failure after the provenance
  insertion rolls back both candidate and gap while retaining the pre-dispatch capture and reading checkpoint.
  Reference validation checks the logical job, purpose and loaded algorithm before actions and again inside
  publication. Earlier lease epochs of the same job remain reusable; another job's capture is refused.
- The real worker now checks ownership inside checkpoint and publication transactions. It returns `lease_lost`
  without publishing when another worker reclaims the lease. Its pipeline stays bound to the tag it originally
  loaded even if another load happens during the provider call; writer-fence refusal propagates.
- Unaccounted reader sources produce an explicitly incomplete capture. This is not full source coverage.
  Missing captures on old externally supplied readings produce an incomplete candidate record in the prepared
  branch; the mandatory-successor-output policy still needs to decide/implement the appropriate live repair door.

### Judgments and deviations to read first

1. **No successor is active.** The prepared adapter's predicate uses the reserved constant and `successors_from`
   only when the constant is in the chain. It is false for every currently admitted vault. The new worker tests
   substitute that predicate to exercise the adapter at the existing tag; they are not successor activation or
   release tests. No public setting or kill switch was added.
2. Lease and stale-writer corrections apply to current tags too: they restore the existing worker contract that a
   reclaimed worker publishes nothing. This is an intentional behavior correction, not a no-behavior-change claim.
   Prerequisite content files are still written earlier in the action path; their transactional/ownership work is
   outstanding and is not covered by the candidate/gap assertions.
3. The prompt proof covers the exact bytes handed to `execute_structured_operation`. It does **not** establish
   final physical requests, provider wrappers, schema repairs, nested correction calls or snapshot file bytes.
   Those must return through the common boundary before activation. The producer inventory is not clean yet.
4. `validate_reference` refuses a checkpoint captured under another algorithm; there is no automatic stale-checkpoint
   live repair/re-read implementation yet. This must be completed with the upgrade-straddling retry matrix.
5. No claim is made that the six requested items, or even all of item 1, are complete. The design's historical
   certification and EP2 requirements have not been weakened or replaced; they remain open. This continuation did
   not reach the requested completion scope.

### Fail-first evidence and assertion policy

All pytest commands below used the isolated environment documented in part 1 and
`python -m pytest -q -n 1 -p no:cacheprovider`, one pytest command at a time.

| Explicit selection | Before implementation | Failure |
|---|---|---|
| `tests/test_gap_capture_publication.py` (original two parameters) | `2 failed in 2.29s` | Both a lease lost during the reader call and a lease lost just before publication still committed a gap |
| `tests/test_gap_reader_capture.py` (initial adapter tests) | `1 error in 0.86s` | The adapter module did not exist |
| `tests/test_gap_reader_capture.py tests/test_gap_capture_publication.py` (cross-job check added) | `1 failed, 5 passed in 2.38s` | A transplanted checkpoint completed under another job |

The stale-writer test was added after the worker scope fix; it is a regression check, not an independently observed
fail-first result. The capture-persistence and publication-rollback tests were also added after the basic adapter.
One initial invocation of the original two-parameter publication file did not retain its asynchronous tool result;
its outcome is unknown and is not counted as evidence. The recorded fail-first invocation above supplies the result.
No killed run was observed.

No existing assertion or xfail changed. All assertions added here check publication, retained inputs, actual prompt
bytes, ownership, rollback or paid-call reuse. The original predecessor F2/F3 characterizations and strict release
xfails remain. No identity/default pin was regenerated or changed.

### Commands and results

The following are the exact selections after the common pytest prefix above. Counts overlap; do not sum them as
unique tests. The final new tests number nine (six reader cases, including the two route parameters, and three
publication cases).

```sh
tests/test_gap_capture_publication.py tests/test_learner_text_gaps_rereview.py
```

`21 passed in 4.25s` after the ownership fix.

```sh
tests/test_gap_reader_capture.py tests/test_gap_capture_publication.py tests/test_learner_text_gaps_rereview.py
```

`23 passed in 4.44s` after the initial reader integration.

```sh
tests/test_identity_pins.py
```

`371 passed in 16.99s`; no identity moved.

```sh
tests/test_gap_reader_capture.py tests/test_gap_capture_publication.py tests/test_learner_text_gaps.py tests/test_learner_text_gaps_review.py tests/test_learner_text_gaps_rereview.py
```

`85 passed in 10.13s` after the cross-job reference check.

```sh
tests/test_gap_reader_capture.py tests/test_gap_capture_publication.py tests/test_input_capture_context.py tests/test_input_capture_store.py tests/test_input_capture_rebuild.py tests/test_effective_defaults_golden.py tests/test_architecture.py tests/test_test_layout.py
```

`61 passed in 47.81s` before the final publication-rollback case was added.

```sh
tests/test_gap_reader_capture.py tests/test_gap_capture_publication.py tests/test_learner_text_gaps_flow.py tests/test_learner_text_gaps_composition.py tests/test_identity_pins.py tests/test_effective_defaults_golden.py tests/test_writer_fence_scopes.py tests/test_diagnosis_input_provenance_landing.py::test_off_f2_a_belief_from_a_renamed_generated_topic_is_withheld tests/test_diagnosis_input_provenance_landing.py::test_on_f2_a_belief_from_a_renamed_generated_topic_is_withheld tests/test_diagnosis_input_provenance_landing.py::test_off_f3_a_summary_over_a_regraded_c4_history_attempt_is_withheld tests/test_diagnosis_input_provenance_landing.py::test_on_f3_a_summary_over_a_regraded_c4_history_attempt_is_withheld
```

Final result: `429 passed, 2 xfailed in 71.73s (0:01:11)`. The xfails are the unchanged predecessor release defects.
This includes all nine new cases, identity/default checks and the worker-scope checks.

`lint-imports --no-cache`: `Contracts: 55 kept, 0 broken.`

```sh
ruff check src/learnloop/algorithm_versions.py src/learnloop/db/stores/content.py src/learnloop/db/stores/learner_model.py src/learnloop/diagnosis/text_gaps/actions.py src/learnloop/diagnosis/text_gaps/capture.py src/learnloop/diagnosis/text_gaps/contract.py src/learnloop/diagnosis/text_gaps/jobs.py src/learnloop/diagnosis/text_gaps/judges.py src/learnloop/diagnosis/text_gaps/pipeline.py src/learnloop/diagnosis/text_gaps/sources.py tests/test_gap_capture_publication.py tests/test_gap_reader_capture.py
```

Final result: `All checks passed!` The lint commands also used the isolated environment. `git diff --check` passed.

### Not run and the exact stopping point

- Resume item 1 with the prerequisite drafter and its checkpoint/file publication, then inline/snapshot diagnosis,
  grading/regrading/joint/offline C4 and deterministic copies. Finish full revision/transport/selection handling
  before any successor chain or release change. Then perform items 2–6 as listed above.
- No new tests used the stale migration-head fixture. It remains untouched. The fixture must be rebuilt by the
  orchestrator before `test_migrations.py::test_repository_carries_a_fixture_at_the_current_migration_head`,
  `test_attempt_application_order_migration.py::test_it_adds_the_table_and_changes_nothing_else`, and the six
  `test_rebuild_orchestrator.py` cases named in part 1 can be accepted. Their assertions were not relaxed.
- Socket/browser/bubblewrap-dependent tests are **not runnable here**. The MCP transport tests were not run.
  No live model, owner-vault, source-copy shadow acceptance or performance census was run.
- No new migration, fixture, generated reference, CLAUDE.md, golden or identity-pin edit. No new upgrade test row,
  full upgrade walk, doctor or EP2 verification. No claim of numerical equivalence across the unbuilt successor.

### Changed and new files, grouped for the orchestrator

Prepared reader/candidate capture (no activation):

- `src/learnloop/algorithm_versions.py` — reserved constant only.
- `src/learnloop/diagnosis/text_gaps/capture.py` — new adapter, scoped owner and reference validation.
- `src/learnloop/diagnosis/text_gaps/contract.py` — source fragments and optional checkpoint capture reference.
- `src/learnloop/diagnosis/text_gaps/sources.py` — source-snapshot preparation for stuck answers.
- `src/learnloop/diagnosis/text_gaps/judges.py` — reader dispatches the boundary's returned prompt.
- `src/learnloop/diagnosis/text_gaps/actions.py` — candidate consumes the reading's frozen reference.
- `src/learnloop/diagnosis/text_gaps/pipeline.py` — adapter scope, checkpoint handoff and publication validation.
- `src/learnloop/db/stores/content.py`, `src/learnloop/db/stores/learner_model.py` — carry the reference into the
  existing text-write row.
- `tests/test_gap_reader_capture.py` — new real-worker capture/retry/rollback tests.

Worker ownership correction:

- `src/learnloop/diagnosis/text_gaps/jobs.py` — checkpoint ownership, publication callback and loaded-tag scope;
  the pipeline file above carries the callback into the transaction.
- `tests/test_gap_capture_publication.py` — new real lease and stale-worker regressions.

Record and ledger:

- `docs/reviews/refactor-d8-provenance.md`, `docs/reviews/refactor-bug-ledger.md`.

Final cleanup: all four isolated scratch subdirectories were empty and were removed with `rmdir`, followed by
their parent. The final diff check passed, and the tip still matches the part 1 commit above.

## Part 3 — prepared producer integration (2026-12-03, uncommitted)

Base/tip: `efc57e87c43e45cc8f5b6ba7052095c996a38483` (part 2). No add or commit was attempted. This pass
only changes item 1. It does **not finish item 1** and must not be treated as permission to activate the tag.
No successor-chain, activation, doctor, EP2, migration, fixture, generated-reference or CLAUDE.md changes.

### Read these judgments first

- The prepared predicate remains false for every admitted algorithm. Tests substitute the predicate; they
  do not insert a successor into the chain. Unknown historical revisions remain incomplete.
- The common implementation moved to `learnloop/input_capture.py`, with the former diagnosis module retaining
  compatibility exports. Attempts importing diagnosis created a forbidden dependency; moving the shared
  boundary fixed it without changing an architecture allowance.
- The shared graph now inventories item/solution, topic, question and source dependencies, retaining supplied
  revisions and hashes and pinned question/source revisions. Missing revisions **and payload hashes** are
  explicit incomplete reasons. This is coverage of dependency kinds, **not full authoritative revision
  coverage**: a retained grading-context hash is not an item-contract revision id, and an old normalized source
  reference may no longer contain its excerpt hash. Do not label those gaps exact by querying current content.
- Physical requests chain through the same capture boundary, including correction requests. Chat Completions
  supplies its request arguments; Responses supplies its body, including instructions outside `input`.
  Receipts and admission still receive their existing prompt, schema and budget. No model request payload is
  modified. Complete provider verification is limited by the sandbox, as recorded below.
- Draft file publication takes the reentrant vault lock **before** the SQLite publication transaction, then
  checks ownership and the capture. The reverse order could deadlock against existing vault writers.
- Live repair handles missing/old reading or draft captures before files exist, and missing/old diagnosis
  outcomes before publication. It records a repair and re-reads, preserving old captures. Foreign-owner
  checkpoints are refused. Already-published stale drafts remain refused: abandoning their deterministic
  output ids and re-reading could orphan or recertify the existing files.

### Producer status

| Producer / concern | Status | Implemented | Still required within item 1 |
|---|---|---|---|
| Gap reader | Done for the previously prepared route | Physical request tracking; missing/stale checkpoint re-read recorded before publication | The common revision and partial-file repair gaps below still apply |
| Prerequisite drafter | Partly | Capture before dispatch, retained shown anchor/prerequisite/concept names, corrected request chain, checkpoint reuse, capture reference on the LO write, ownership before files and final ledger publication; missing draft checkpoint repaired before files | Repair after partial file/edge publication; complete dependency identity inventory |
| Inline diagnosis | Partly | Capture before dispatch, physical request chain, durable paid outcome checkpoint, reuse after publication interruption, ownership/fence at publication, recorded missing/stale checkpoint re-read | Complete per-input revision inventory and adversarial transitive producer race matrix |
| Snapshot diagnosis | Partly | Export file hashes/lengths and frozen records captured before file access; separate export capture; typed entry selections for reported, whole, outside and unreported reads; inline reference and selection published together | Per-entry named-fragment inventory and full source/item/question revision payloads, including adversarial F3 coverage |
| Grade/regrade | Partly | Actual blind request captured; attempt and request identity validated against the newly committed epoch; publication capture links request, contract, epoch and evidence ids; regrade binds a distinct request to revision 1 | Durable paid-result checkpoint/recovery across a live grade publication interruption; full contract/source identity inventory |
| Joint/offline grading and planted evaluation | Partly | Actual joint history captured (never added to blind context); offline records retain capture ids and reuse valid paid checkpoints; missing/stale grade checkpoints re-read; planted result retains request capture | Repair audit must survive an interrupted/failed offline re-read; live-equivalent ownership and full transitive revision proof |
| Offline diagnosis | Partly | Uses the same inline/export adapter; receipt persists capture and selection, validated on insertion; static history without revision stamps stays incomplete | Validate/repair already-completed diagnosis receipts on resume; durable result checkpoint before publication |
| Deterministic copies | Partly | Live hypothesis materialization and candidate promotion retain frozen origins; authored correction captures exact facet payloads; same-text hypothesis versions carry original selections without a new capture | Replay that must append a previously unseen hypothesis still returns the predecessor record; mixed legacy/source origin coverage needs an explicit prepared policy |
| Physical wrappers / corrections | Done for common dispatch and wired chat providers, verification limited | Every `model_call` in the capture scope freezes its actual prompt/envelope before sending; parent links preserve earlier inputs; capture failure prevents send | Socket-based provider integration tests are not runnable here; no live verification |
| Full dependency revisions | Partly | Typed supplied revisions/hashes, pinned question/source ids, expanded grading stamps, unknown reasons, frozen-parent graph reuse | Full authoritative per-producer revision/payload inventory and two-connection barrier tests for nested/cyclic F3 |

No activation, release-policy, numerical equivalence or full item-1 completion claim is made. Part 1's later
items and part 2's unchanged strict xfails remain outside this pass.

### Fail-first and corrections

Each main producer was exercised failing before its wiring and then with a predecessor path that writes no
captures. Existing behavior assertions were not weakened. The following are the meaningful fail-first results
(intermediate fixture/import mistakes are distinguished from product failures):

| Explicit test file(s) | Before wiring / fix | What failed |
|---|---|---|
| `test_gap_drafter_capture.py` | `1 failed, 1 passed in 2.06s` | Draft not captured before dispatch |
| `test_split_diagnosis_capture.py` | `2 failed, 1 passed in 2.56s` | Inline/export inputs not captured; preceding `2 failed, 1 passed in 2.53s` was a fixture configuration mistake |
| Same, adding paid checkpoint | `1 failed, 3 passed in 2.74s` | Paid result lost before publication |
| `test_capture_transport.py` | `2 failed in 1.81s` | No physical/correction capture context |
| `test_grading_capture.py` | `1 failed, 1 passed in 2.40s` | Grade had no request capture |
| Same, adding regrade | `1 failed, 2 passed in 2.46s` | New epoch had no bound reference |
| `test_offline_grading_capture.py` | `2 failed, 2 passed in 2.81s` | Blind/joint checkpoint lost capture |
| `test_gap_reader_capture.py` | `1 failed, 6 passed in 2.61s` | Old-algorithm checkpoint repeatedly refused instead of re-read |
| `test_capture_copies.py` | `1 failed, 1 passed in 2.78s` | Materialized hypothesis dropped captured origins |
| `test_input_capture_context.py` | `1 failed, 5 passed in 2.15s` | Non-answer revision nodes missing |
| `test_offline_grading_capture.py`, planted addition | `1 failed, 4 passed in 2.87s` | Joint evaluation had no retained request capture |
| `test_split_diagnosis_capture.py`, repair addition | `1 failed, 9 passed in 3.51s` | Missing-capture paid outcome was repeatedly released |
| `test_offline_grading_capture.py`, repair additions | `2 failed, 5 passed in 2.76s` | Unbound completed checkpoints were reused |
| Same, offline diagnosis addition | `1 failed, 8 passed in 3.34s` | Diagnosis receipt lacked capture |
| `test_capture_copies.py`, same-text version | `1 failed, 2 passed in 2.80s` | New version flattened the reference |
| Same, authored correction | `1 failed, 4 passed in 2.95s` | Correction had no reference; preceding `2 failed, 3 passed in 2.88s` was a one-facet fixture mistake |
| `test_capture_transport.py`, full envelope | `1 failed, 2 passed in 1.87s` | Physical input lacked the envelope channel |
| `test_input_capture_context.py`, pinned refs | `1 failed, 6 passed in 2.20s` | Known source/question revisions discarded |
| `test_gap_drafter_capture.py`, lock order | `1 failed, 3 passed in 2.34s` | No outer vault lock before the transaction |
| Same, missing draft checkpoint | `1 failed, 4 passed in 2.28s` | Missing draft capture repeatedly refused |

Assertion edits: no existing behavior assertion changed. The existing reader persistence-failure test patches
the implementation at its new module location. The new diagnosis test initially counted one root; after
physical tracking it counts two and asserts the physical hash and parent link as well as the root hash.
The pinned-source test now constructs `Inputs` with retained metadata directly: legacy `Inputs.of` strips span
hashes. Its assertions still require the exact revision/hash and explicit unknown question payload. This does
not change that predecessor normalizer. The identity registry only classifies the new grading adapter's two
hash call sites and the authored-copy facet hash as provenance-only; no expected identity value was edited or regenerated.

### Verification commands and results

All Python/tests/lints use this exact isolated prefix, after creating the four scratch directories:

```sh
env -i PATH="$PWD/.venv/bin:$PATH" HOME="$PWD/.codex-scratch/home" CODEX_HOME="$PWD/.codex-scratch/codex" \
  LEARNLOOP_CONFIG_DIR="$PWD/.codex-scratch/cfg" LANG=C.UTF-8 TMPDIR="$PWD/.codex-scratch/tmp"
```

Append `python -m pytest -q -n 1 -p no:cacheprovider` and these explicit files for the final producer run:

```sh
tests/test_gap_reader_capture.py tests/test_gap_drafter_capture.py tests/test_gap_capture_publication.py
tests/test_split_diagnosis_capture.py tests/test_grading_capture.py tests/test_offline_grading_capture.py
tests/test_capture_transport.py tests/test_capture_copies.py tests/test_input_capture_context.py
tests/test_input_capture_store.py tests/test_input_capture_rebuild.py tests/test_diagnosis_input_provenance.py
tests/test_diagnosis_history_modes.py tests/test_learner_text_gaps.py tests/test_learner_text_gaps_review.py
tests/test_learner_text_gaps_rereview.py tests/test_learner_text_gaps_flow.py tests/test_learner_text_gaps_composition.py
tests/test_regrade_contract_replay.py tests/test_diagnostic_augmentation.py tests/test_diagnose_review.py
tests/test_openai_chat_client.py
```

Result: **`363 passed in 45.89s`**. Earlier broad checkpoints were `283 passed in 31.08s` and
`448 passed in 104.02s`; those overlap this run and must not be summed as unique coverage.
The final combined pin/default/architecture command used:

```sh
python -m pytest -q -n 1 -p no:cacheprovider tests/test_identity_pins.py tests/test_effective_defaults_golden.py tests/test_architecture.py tests/test_joint_grading_builder.py tests/test_writer_fence_scopes.py tests/test_test_layout.py
```

Result: `1 failed, 416 passed in 101.05s`. The only failure was the inventory of unregistered hash sites:
the new authored-copy helper needed a provenance-only entry. **No identity pin moved.** After that entry,
`python -m pytest -q -n 1 -p no:cacheprovider tests/test_identity_pins.py` returned
**`371 passed in 17.07s`**. The other 46 checks passed in the combined run; they were not repeated after
the registry-only fix. Below-tag shape/no-capture cases and existing prompt/identity/default tests support
predecessor preservation for the tested paths; no broader equivalence is claimed.

`ruff check --no-cache` on every changed/new Python file: **`All checks passed!`**.
`lint-imports --no-cache`: **`Contracts: 55 kept, 0 broken.`**
`git diff --check`: passed. Neither architecture ratchet nor defaults/golden files were edited.

One erroneous test selection included socket fixtures:

```sh
python -m pytest -q -n 1 -p no:cacheprovider tests/test_capture_transport.py tests/test_openai_chat_client.py tests/test_chatgpt_plan_provider.py tests/test_model_call_receipt_owners.py
```

Result: **`3 failed, 41 passed, 31 errors in 4.39s`**. The socket-based cases in the last two files are
**not runnable here**; server setup was blocked with `PermissionError: [Errno 1] Operation not permitted`.
This selection violated the instruction to exclude socket tests in advance; it was not retried or worked
around. No socket opened successfully and no live/paid request occurred. No test run was killed.

No browser, GUI, uv, fixture rebuild, external checkout/private config read, systemd-run, bubblewrap, git add
or git commit. Existing migration-head fixture limitations from parts 1/2 remain unverified and unchanged.
No owner-vault, live model, provider-network, full-suite, activation, doctor or EP2 acceptance was run.

### Changed/new files, grouped

- Shared boundary/dispatch: new `src/learnloop/input_capture.py`; compatibility
  `src/learnloop/diagnosis/input_capture.py`; `src/learnloop/ai/execution.py`;
  `src/learnloop/ai/providers/{chatgpt_plan,openai_chat}.py`.
- Grading: new `src/learnloop/attempts/input_capture.py`;
  `src/learnloop/attempts/{attempts,blind_grading,grading,grading_support,regrade}.py`;
  `src/learnloop/diagnosis/{diagnostic_augmentation,offline_review/runner}.py`.
- Diagnosis: new `src/learnloop/diagnosis/split/capture.py`;
  `src/learnloop/diagnosis/split/{contract,diagnoser,jobs}.py`; `src/learnloop/db/stores/diagnoses.py`.
- Draft/reader: `src/learnloop/diagnosis/text_gaps/{actions,capture,judges,pipeline}.py`.
- Copies/publication: new `src/learnloop/diagnosis/copy_capture.py`;
  `src/learnloop/diagnosis/{causal_attribution,misconceptions}.py`;
  `src/learnloop/db/stores/{causal,write_provenance}.py`.
- New tests: `tests/test_{capture_copies,capture_transport,gap_drafter_capture,grading_capture,offline_grading_capture,split_diagnosis_capture}.py`.
- Existing tests: `tests/{identity_pins_helpers,test_gap_reader_capture,test_input_capture_context}.py`.
- Records: this file and `docs/reviews/refactor-bug-ledger.md`.

Final cleanup: scratch contained no files; the four isolated directories and their parent were removed.
Added lines and new files contain no machine-specific home or temporary paths. Final diff check passed.
Tip remains `efc57e87c43e45cc8f5b6ba7052095c996a38483`; all part 3 work is in the working tree.

## Part 4 — producer recovery and retained payloads (2026-12-03, working tree)

Base/tip: `caef398a15` (committed part 3). No staging or commits were attempted. This is still **not a
completed D8 landing**. No successor-chain, activation, migration, fixture, generated-reference, CLAUDE.md,
default, golden or identity-pin change. Doctor was not started: the prerequisite five-item completion gate
has not been met.

### Read these judgments first

- Partial-file repair preserves the checkpoint's original concept, learning-object and edge ids. It records a
  new live repair capture under the current job/algorithm, with `partial_draft_original_inputs_unverified`,
  and finishes the existing idempotent publication. It neither pays to draft a competing object nor certifies
  the old model input from today's files. Old captures remain immutable. This is an intentionally incomplete
  repair, not a historical promotion. The covered route is the reader-owned gap worker.
- Live paid-grade recovery uses the existing `model_work_checkpoints` workflow store. The stable client
  `submission_id` owns the saved draft, original attempt/request ids, full grading run and capture. Recovery
  validates the draft, algorithm, request owner/purpose, exact operation prompt and sample count, then runs
  normal validation/publication. Identical answer text alone never authorizes reuse. Calls without a
  submission id retain paid work under the request id but do not yet expose a public recovery door; regrade
  recovery is also still open. A changed context or algorithm is refused rather than silently re-certified.
- Pinned payload inventory reads explicit assessment-contract ids and source extraction/span ids. It does
  not query current source heads to guess an old revision. Stored payload hashes and table/id/column locators
  identify retained bytes; they do not claim that optional prompt/export bytes still exist.
- Grade requests now retain the actual assessment contract separately from their rendered grading context.
  The contract is ensured before dispatch (without saving a forecast item snapshot); method-explicit regrade
  passes its already-pinned contract. This is additional prepared-path persistence, not a no-write-change claim.
- An unseen hypothesis version during prepared replay raises `CaptureIntegrityError` requiring live repair
  before its provenance callback reads current closures or appends raw hypothesis/provenance/capture rows.
  Existing identical versions still take the store's existing early return. This does not implement doctor or
  the mandatory-unbound-output classifier.

### Status of this pass's five items

| Item | Status | Implemented and tested | Still required |
|---|---|---|---|
| 1. Authoritative inventory, snapshot names, producer races | Partly | Pinned contract payload hashes/locators alongside rendered item fragments; actual grade/regrade contract fragments; question payloads when their recorded contract matches; pinned source span payloads, with missing spans explicit; per-entry snapshot named-fragment metadata; nested three-node/cyclic diagnosis races before freeze and during the model call using a separate SQLite connection | Complete per-producer trace for all source kinds; mixed/multiple source-reference coverage; full earlier-read payload identity proof for non-grading dependencies; snapshot race/parity matrix. Do not infer universal completeness from the dependency-kind inventory |
| 2. Interrupted live grading publication | Partly | Stable-submission recovery preserves the paid run and original capture through rolled-back publication, publishes one attempt, makes no second paid call | Regrade recovery and explicit recovery for callers without a submission id; stale/missing/cross-owner paid checkpoint matrix |
| 3. Offline completed diagnosis validation and durable repair audit | Done for requested slice | Completed receipts validate owner, algorithm and typed fragment selection. Missing/stale captures and absent selected fragments trigger recorded repair before re-read. Blind/joint grade repair audits survive interrupted re-reads and survive failure-row replacement | The separate part-3 gap of a first offline diagnosis outcome interrupted before initial publication remains; broader foreign-owner/algorithm matrix still needed |
| 4. Stale partially published draft repair | Partly | Reader-owned worker repairs concept-only and files-plus-edge publication without redrafting or replacing existing files; preserves original ids and graph edges; resulting provenance remains incomplete | Non-reader draft sources and additional edge-only/stale-algorithm/lease-loss repair matrix |
| 5. Unseen replay hypothesis | Done for prepared path | Refuse and require live repair; raw capture/provenance/diagnosis/hypothesis snapshots unchanged after failure | Actual successor acceptance remains gated by activation, outside this pass |

### Revision/payload inventory and its limits

| Producer/input | Retained authority | Unknown/incomplete cases |
|---|---|---|
| Blind, joint, offline and planted grading | Exact request/context hash, actual assessment-contract id and canonical contract payload hash, answer fragment hash; publication still binds epoch/evidence/request | Unstamped joint history; absent or foreign pinned contract is refused. Non-submission/regrade paid recovery is not complete |
| Inline diagnosis current/history | Original grading marks; recursively expanded dependency graph; all explicitly pinned assessment-contract payloads; retained current rendering and shown topic names | Earlier-read source/question payload identity is not fully inventoried; legacy C4 remains `legacy_dependency_revision_unknown` even if current rows exist |
| Snapshot diagnosis | Frozen entry bytes/hash/size and entry-specific `(topic, role, shown name, name hash)` metadata; original selection semantics unchanged | `@outside` and `@unreported` remain incomplete; exported files are temporary, so hashes alone do not establish later byte availability |
| Stuck-answer reader / prerequisite drafter | Existing retained answer/prompt/name fragments and grading stamps; pinned contract and source payload inventory is shared | Other reader source kinds still use the existing unaccounted-input reasons; drafter's whole context is retained by hash but not every indirect non-answer field has a prior-read revision stamp |
| Learner questions | Recorded question id and matching assessment-contract pin, question text hash and row locator, contract payload | Missing question, missing/mismatched contract or unproved earlier-read payload stays uncertain; no current contract is substituted |
| Canonical sources | Explicit extraction resolves its immutable revision; every requested stored span is hashed and individually located | Missing spans are explicit incomplete nodes. No excerpt is inferred from a source asset hash. Multi-reference alias/partial cases still need adversarial tests |
| Deterministic copies | Existing capture roots and selections, existing authored facet hashes; replay reuses recorded versions | An unseen replay version now refuses; unaccounted/legacy origins remain incomplete |

### Fail-first evidence and assertion changes

Every pytest command used the isolated environment below, `python -m pytest -q -n 1 -p no:cacheprovider`,
and only explicit files or test nodes. Counts overlap and are not additive unique coverage.

| Selection / stage | Result | Observation |
|---|---|---|
| `test_input_capture_context.py::test_authoritative_contract_is_retained_alongside_rendered_item` and `test_split_diagnosis_capture.py::test_snapshot_entry_retains_its_shown_names` | `2 failed in 2.68s` | Missing authoritative contract node and missing per-entry `names` |
| `test_input_capture_context.py::test_source_inventory_keeps_missing_spans_visible` | `1 failed in 1.88s` | Initial partial-span implementation incorrectly claimed complete when one requested span was absent |
| `test_grading_capture.py::test_paid_grade_survives_interrupted_publication` | `1 failed in 2.42s` | Retry paid for a second grading |
| `test_offline_grading_capture.py::test_offline_repair_audit_survives_failed_reread` and `::test_completed_offline_diagnosis_is_validated_and_repair_is_durable` | `3 failed in 2.91s` | Interrupted blind/joint repairs stayed completed without audit; diagnosis resume skipped the invalid receipt |
| `test_gap_drafter_capture.py::test_stale_partial_draft_is_repaired_without_orphaning_files` | `2 failed in 2.31s` | Concept-only partial draft was paid for twice; files/edge partial draft stayed refused |
| `test_gap_drafter_capture.py tests/test_capture_copies.py`, unseen-replay addition | `1 failed, 12 passed in 3.77s` | Replay accepted an unseen interpretation |
| `test_grading_capture.py::test_grading_request_retains_authoritative_contract_payload` | `1 failed in 2.66s` | Context hash stood in for actual contract revision |

No assertion in a pre-existing test was removed or weakened. The new partial-file test originally asserted
byte equality for *every* YAML file, incorrectly including the relations file to which the missing edge must
be appended. That new test's snapshot now excludes `relations.yaml`; it separately requires equality of every
old edge and exactly the expected edge-id set. This is a correction to the new test's scope, and is the only
assertion-scope correction to review. Other added assertions were strengthened (the race's deepest dependency
must be absent from direct diagnosis reads; it is reached through two C4 edges).

The race tests are additional regression evidence, not separately observed fail-first product failures.
Their first two runs failed during fixture construction (`4 failed, 23 passed in 5.41s`, then
`4 failed, 20 passed in 4.87s`): a real blind grade already owns an immutable unique receipt. The fixture now
suppresses only blind receipt creation while seeding legacy joint receipts; it does not bypass schema guards.
A serializer mistake in the new selection validation produced `1 failed, 11 passed in 3.50s`; passing canonical
JSON to the existing resolver fixed it. The initial overly broad new YAML assertion produced
`1 failed, 16 passed in 3.56s`. No run was killed.

### Commands and verification

All Python/test/lint commands used:

```sh
env -i PATH="$PWD/.venv/bin:$PATH" HOME="$PWD/.codex-scratch/home" CODEX_HOME="$PWD/.codex-scratch/codex" \
  LEARNLOOP_CONFIG_DIR="$PWD/.codex-scratch/cfg" LANG=C.UTF-8 TMPDIR="$PWD/.codex-scratch/tmp"
```

Final affected-test command (after that prefix):

```sh
python -m pytest -q -n 1 -p no:cacheprovider tests/test_gap_reader_capture.py tests/test_gap_drafter_capture.py tests/test_gap_capture_publication.py tests/test_split_diagnosis_capture.py tests/test_grading_capture.py tests/test_offline_grading_capture.py tests/test_capture_transport.py tests/test_capture_copies.py tests/test_input_capture_context.py tests/test_input_capture_store.py tests/test_input_capture_rebuild.py tests/test_diagnosis_input_provenance.py tests/test_diagnosis_history_modes.py tests/test_learner_text_gaps.py tests/test_learner_text_gaps_review.py tests/test_learner_text_gaps_rereview.py tests/test_learner_text_gaps_flow.py tests/test_learner_text_gaps_composition.py tests/test_regrade_contract_replay.py tests/test_diagnostic_augmentation.py tests/test_diagnose_review.py tests/test_openai_chat_client.py
```

Result: **`379 passed in 52.85s`**. This includes 16 added parameter cases. Tests retain predecessor no-capture
assertions and exact operation-prompt hash checks; this is evidence for those paths, not a universal numerical
or behavior-equivalence claim.

The combined invariant command was:

```sh
python -m pytest -q -n 1 -p no:cacheprovider tests/test_identity_pins.py tests/test_effective_defaults_golden.py tests/test_architecture.py tests/test_joint_grading_builder.py tests/test_writer_fence_scopes.py tests/test_test_layout.py
```

Result: `1 failed, 416 passed in 100.31s (0:01:40)`. The failure was the function-local cross-domain import
ratchet: the grading capture's assessment-contract helper was imported inside the function. It was moved to
module scope; no architecture allowance or frozen inventory was edited. **No identity pin moved.**

Earlier successful targeted commands (same prefix and pytest flags):

| Explicit selection | Result |
|---|---|
| `tests/test_input_capture_context.py tests/test_split_diagnosis_capture.py` after initial payload/name changes | `19 passed in 4.28s` |
| Same selection after race fixture correction | `24 passed in 5.26s` |
| `tests/test_grading_capture.py` after paid recovery | `4 passed in 2.86s` |
| `tests/test_offline_grading_capture.py tests/test_split_diagnosis_capture.py tests/test_grading_capture.py` | `31 passed in 5.85s` |
| `tests/test_capture_copies.py tests/test_input_capture_rebuild.py tests/test_identity_pins.py` | `379 passed in 18.53s` |
| `tests/test_grading_capture.py tests/test_offline_grading_capture.py tests/test_regrade_contract_replay.py` | `22 passed in 7.89s` |
| `tests/test_split_diagnosis_capture.py::test_nested_producer_race_is_frozen_or_explicitly_incomplete` after requiring an indirect leaf | `4 passed in 3.32s` |

`lint-imports --no-cache`: **`Contracts: 55 kept, 0 broken.`**
`ruff check --no-cache` on all 16 changed Python files: **`All checks passed!`** after binding the partial-repair
callback's loop values. Its first run reported two B023 findings; no behavioral assertion was involved.

### Changed files, grouped for the orchestrator

No new files. Suggested logical review groups (not commits):

- Input authority and snapshot metadata: `src/learnloop/input_capture.py`,
  `src/learnloop/db/stores/input_captures.py`, `src/learnloop/diagnosis/split/capture.py`,
  `tests/test_input_capture_context.py`, `tests/test_split_diagnosis_capture.py`.
- Grading contract identity and paid submission recovery: `src/learnloop/attempts/input_capture.py`,
  `src/learnloop/attempts/attempts.py`, `src/learnloop/attempts/regrade.py`, `tests/test_grading_capture.py`.
- Offline resume/audit: `src/learnloop/db/stores/diagnosis_review.py`,
  `src/learnloop/diagnosis/offline_review/runner.py`, `tests/test_offline_grading_capture.py`.
- Partial draft repair: `src/learnloop/diagnosis/text_gaps/capture.py`, `tests/test_gap_drafter_capture.py`.
- Unseen replay refusal: `src/learnloop/diagnosis/causal_attribution.py`, `tests/test_capture_copies.py`.
- Record and ledger: `docs/reviews/refactor-d8-provenance.md`, `docs/reviews/refactor-bug-ledger.md`.

### Not run, deviations and next work

- The five requested items were not all completed. Items 1, 2 and 4 remain partial as listed above. Work proceeded
  to the independently testable recovery/refusal slices after identifying those remaining inventory gaps;
  this deviates from fully closing each item before beginning the next. Doctor is deliberately untouched.
- No public recovery path yet exists for a paid regrade or a direct grade without client submission identity.
  Stale/missing live paid checkpoints currently refuse; they still need the separately audited live re-read flow.
- The partial-file repair is exercised for reader-owned drafts, including concept-only publication. Other
  drafter sources and edge-only/stale-algorithm/ownership-loss interleavings need explicit coverage.
- Socket/browser/bubblewrap-dependent tests are **not runnable here** and were not selected. No network, GUI,
  model service, owner vault, other checkout, private config, `uv`, systemd-run or bubblewrap was used.
- The stale migration-head fixture remains untouched and its dependent checks remain unverified as documented
  in parts 1–3. No fixture rebuild, generated-reference edit, activation walk, full suite or source-copy shadow
  comparison was run. No source commits were made, so pin checks are working-tree checks, not post-commit checks.
- The new partial-file test's relations-file assertion scope correction is disclosed above. Existing behavioral
  assertions and strict predecessor release xfails remain unchanged. No identity/default/golden was regenerated.

Final check after moving the import (same isolated environment):

```sh
python -m pytest -q -n 1 -p no:cacheprovider tests/test_identity_pins.py tests/test_architecture.py::test_function_local_domain_imports_match_the_frozen_edge_inventory tests/test_grading_capture.py
```

Result: **`377 passed in 20.94s`**. No pin moved. The other 45 invariant checks already passed in the combined
run and were not repeated after the import-only correction. Final targeted Ruff check on the moved import:
`All checks passed!`. `git diff --check` passed. Scratch contained no files; its four empty subdirectories and
parent were removed. The unchanged tip is `caef398a15f4cde64547711d1a13563430fcedd9`.

## Part 5 — successor attempt stopped at the identity gate (2026-12-03)

Base and unchanged tip: `c012cadc938ddf8d9b4f509d12dd01640c669f99`. No staging or commits.
**Do not land this working tree.** The task's binding rule says a moved identity pin means stop and explain;
that happened during item 1. No pin or default golden was regenerated, no behavioral assertion was weakened,
and no release, historical certification, doctor or EP2 implementation was started.

### Read these judgments first

- Item 1 is **partly done**, not an accepted successor landing. The reserved constant is appended to the chain,
  with matching upgrade/test rows. Those rows currently name `idempotent_projection`, an intermediate wiring
  choice, **not** the agreed final historical-reconstruction activation. The custom activation must replace both
  rows before landing. This working tree enables producer captures while retaining the old release rule; that
  intermediate state is not the owner's requested final policy and must not be deployed.
- Items 2, 3 and 4 are **not done** in this pass. Inherited conservative reconstruction and explicit-reference
  validation remain exactly as in parts 1–4. Complete retained-payload historical certification is still absent.
- Nine computed identity values differ from their checked-in pins. The only production changes in this pass
  are the chain entry, its descriptive comment and the upgrade table row. Appending the tag changes
  `LATEST_ALGORITHM_VERSION` and the default config. The identity harness's `init_config` reads
  `DEFAULT_CONFIG_TEXT`, so its new-vault inputs track that default. These failures do not establish a changed
  identity at an explicitly fixed predecessor tag. They also do not authorize silently accepting new draws.
  The task explicitly requires stopping on moved pins, so no regeneration or fixture normalization was attempted.
- Four converted nested-C4 race cases now run a real upgrade after seeding predecessor grades. They fail because
  they reuse the predecessor's bound `Repository` after reloading only the vault. The writer fence correctly
  rejects the next capture. Resume by opening a successor-bound repository; the separate raw SQLite mutation
  in those tests must also be reviewed for the now-active fence. Do not weaken the fence or race assertions.
- The two default-golden failures show only the intended algorithm label change; the golden remains untouched
  because this attempt stopped before completion. No broad no-behavior-change or numerical-equivalence claim.

### Per-item status and assertion changes

| Item | Status | Working-tree changes / remaining |
|---|---|---|
| 1. Successor | Partly | Added chain/upgrade/test rows and two fail-first gate tests; six producer test files use real successor tags rather than replacing `enabled`. Identity gate and four converted race fixtures remain failing; custom final activation and upgrade walk remain |
| 2. Capture-backed release | Not done | Old switch still controls release at all admitted tags; capture-only source and predecessor byte comparisons remain |
| 3. Historical activation | Not done | Retained exact receipt matrix, certification, custom activation, idempotence and crash/recovery verification remain |
| 4. Doctor | Not done | Mandatory unbound-output classification, doctor integrity reporting and successor no-raw-write acceptance remain |

Existing behavior assertions are unchanged. Predecessor cases explicitly use the previous constant instead of
following the changing latest default. The parameterized old/new cases retain their original assertions and
parameter names. The nested race fixture now seeds at the predecessor and upgrades before the current answer;
its new `assert upgrade(...).upgraded` checks that transition. The two new successor tests require the immediate
chain link, matching predecessor and real gate on/off behavior. No strict xfail changed.

Computed pin mismatches (the golden file itself has no edits):

- `A1-A4.manifest_hash.init`
- `C3.boundary.init`, `C3.boundary_offer.init`
- `C3b.chooser`, `C3b.chooser_offer`, `C3b.start_key`, `C3b.start_key_offer`
- `C5.init`, `C6.init`

### Exact commands and results

All Python and Ruff commands below use this prefix, with the four scratch directories created first:

```sh
env -i PATH="$PWD/.venv/bin:$PATH" HOME="$PWD/.codex-scratch/home" CODEX_HOME="$PWD/.codex-scratch/codex" \
  LEARNLOOP_CONFIG_DIR="$PWD/.codex-scratch/cfg" LANG=C.UTF-8 TMPDIR="$PWD/.codex-scratch/tmp"
```

Fail-first, before the chain/table changes:

```sh
python -m pytest -q -n 1 -p no:cacheprovider tests/test_input_capture_successor.py
```

`2 failed in 1.89s`: no immediate link; real gate false at the reserved successor.

```sh
python -m pytest -q -n 1 -p no:cacheprovider tests/test_grading_capture.py
```

`4 failed, 1 passed in 2.62s`: all successor cases refused the unknown tag; the explicit predecessor case passed.

After the chain/table edits and producer test conversion:

```sh
python -m pytest -q -n 1 -p no:cacheprovider tests/test_input_capture_successor.py tests/test_gap_reader_capture.py tests/test_gap_drafter_capture.py tests/test_split_diagnosis_capture.py tests/test_grading_capture.py tests/test_offline_grading_capture.py tests/test_capture_copies.py tests/test_identity_pins.py tests/test_effective_defaults_golden.py
```

`15 failed, 414 passed in 24.88s`. Breakdown: producer/gate files **51 passed, 4 failed**; identities
**362 passed, 9 failed**; defaults **1 passed, 2 failed**. Counts overlap earlier commands and must not be summed.
No run was killed. No test command followed the identity stop.

```sh
ruff check --no-cache src/learnloop/algorithm_versions.py src/learnloop/ops/upgrades.py tests/test_upgrades.py tests/test_input_capture_successor.py tests/test_gap_reader_capture.py tests/test_gap_drafter_capture.py tests/test_split_diagnosis_capture.py tests/test_grading_capture.py tests/test_offline_grading_capture.py tests/test_capture_copies.py
```

Initial result: four F401 unused imports left by removing the predicate patches. Removed only those imports
as final cleanup; no behavioral fixes after the stop. Final result recorded below.

### Changed/new files, grouped for the orchestrator

- Successor wiring (modified): `src/learnloop/algorithm_versions.py`, `src/learnloop/ops/upgrades.py`,
  `tests/test_upgrades.py`.
- Fail-first successor tests (new): `tests/test_input_capture_successor.py`.
- Real-tag producer fixtures (modified): `tests/test_gap_reader_capture.py`, `tests/test_gap_drafter_capture.py`,
  `tests/test_split_diagnosis_capture.py`, `tests/test_grading_capture.py`,
  `tests/test_offline_grading_capture.py`, `tests/test_capture_copies.py`.
- Record and verification blockers (modified): this file and `docs/reviews/refactor-bug-ledger.md`.

### Not run, constraints and deviations

No upgrade-table test command, predecessor release matrix, historical certification matrix, doctor check,
shadow acceptance, full suite, live model or EP2 work. Socket/browser/bubblewrap tests are **not runnable here**
and were not selected. The prohibited fixture rebuild and generated-reference regeneration remain undone.
No private config, credentials, other checkout, owner vault, network, GUI, uv, systemd-run, git add or commit.
All source edits remain uncommitted, so the identity result is a working-tree check, not a post-commit check.

The requested pass was not completed because its explicit identity-stop rule fired in item 1. The intermediate
projection-only upgrade row is disclosed above and is not the agreed final activation. No allocated tag or
migration number was duplicated in this new part; the older design still contains its original obsolete proposal
and reservation discussion. That pre-existing document-wide numbering cleanup is not completed here.

Final cleanup: the repeated targeted Ruff command returned `All checks passed!`; `git diff --check` passed.
The four scratch subdirectories and their parent were empty and removed with `rmdir`. No identity/default golden
or existing behavioral assertion changed during cleanup. Tip is unchanged; all changes above are in the working tree.

## Part 6 — completion at the capture tag (2026-12-03/04, Opus)

Base: part 5's tip `1010114c9a`. Each step is its own commit on `refactor/d8-provenance`; the orchestrator lands.
Numbers: the tag and the capture migration keep the numbers reserved in part 1 (named there and in
`algorithm-mvp-0.82.md`); renumber both there if another landing takes them first.

### What the tag does

From the capture tag an accounted producer (gap reader and drafter, inline and snapshot diagnosis, blind and joint
grading and regrade, offline grading and diagnosis, deterministic copies, physical transport requests) freezes what it
sends before dispatch, and chat releases a model-written text only through that capture (the old switch decides only
below the tag). The activation completes the predecessor's replay, freezes history once (certified only from retained
prompts, else labelled), then runs the idempotent projection. An ordinary rebuild at the tag writes no provenance;
doctor reports a missing capture. Full summary: `algorithm-mvp-0.82.md`.

### Per item

| Item | Status | What was done |
|---|---|---|
| 1. Green at the successor | done | Chain-pinned tests shifted by script (`SUCCESSOR_CHAIN[-N]`, `[-N:]`, `[-N:-M]` one further; the latest tag's literal; tuple tails); the nine tag-reading identity pins (the same nine the previous tag moved) and the defaults/placement goldens regenerated by their writers; the CLI's `--to` default by hand; race fixtures fixed; head fixture rebuilt by the CLAUDE.md procedure from origin/main's 278 file, README section |
| 2. Capture-backed release | done | `learner_context.default_provenance` returns `captured_write_provenance` at the tag; inline rows (unaccounted producers, history without its activation capture) are held back; predecessor characterizations pinned to the predecessor with every assertion and strict xfail unchanged |
| 3. Activation | done | `legacy_diagnosis_inputs_then_projection` (see deviation 1); certification matrix (complete, missing, withheld, trimmed and duplicate receipts; original and renamed titles; kept and replaced contracts; nested C4; copies) in `tests/test_legacy_capture_certification.py`; walk, idempotence, no model call in `tests/test_capture_tag_activation.py`; the table's own death/recovery/rerun matrix in `tests/test_upgrades.py` |
| 4. Integrity | done | `no_provenance_writes` around the rebuild at the tag; `integrity_problems` warned by rebuild and reported by doctor (`input_captures:integrity`) |
| 5. Payload reporting / EP2 | done for the adapter | `input_captures.packet_detail`; EP2's manifest is not on main, so no packet row is written |
| 6. Producer tails | partly | Regrade paid-result recovery (blind path). Not done: a live grade without a submission id has no recovery door (its paid run is kept under the request id); draft repair for non-reader sources and its interleavings; a full earlier-read payload inventory for every producer and source kind; the vault-door (non-blind) regrade has no paid checkpoint |
| 7. Verification | see below | |
| 8. Owner copies | not done | No owner-lane copies exist under this worktree's `fixtures-local`; none were made or looked for. The orchestrator's gate runs the upgrade walk on copies |

### What changed in the Codex draft, and why

- `diagnosis/input_capture.py` (an unused compatibility re-export) removed; tests import `learnloop.input_capture`.
- `input_captures.reconstruct_legacy` replaced by `legacy_captures.reconstruct_legacy`: the draft labelled every
  historical write incomplete and never read retained payloads, which Q1 requires for certification.
- `dependency_graph` reads a historical row through its frozen capture; the draft labelled every historical origin
  unknown forever, so no new capture over any pre-tag history could be complete.
- The part-5 placeholder upgrade row (`idempotent_projection`) replaced by the custom activation.
- `CaptureIntegrityError` moved into `write_provenance` (re-exported from the capture store) so the rebuild guard's
  `ProvenanceWriteInReplay` is one.
- `input_capture.enabled` reads the tag defensively and at module import (no lazy chain lookup).
- Two "predecessor never captures" tests leaked their patch into other tests at -n 4 (ledger D8-24).
- Kept as built: the store, migration, schema guards, fences, producer adapters, transport capture, live recovery,
  offline validation, partial draft repair and the replay refusal for an unseen hypothesis version.

### Deviations from the design

1. **The activation first runs the predecessor's own whole-vault replay** (kept), then freezes, then projects (Q4's
   default was labelled reconstruction then projection). Evidence: on the head fixture at the predecessor the first
   rebuild appends 71 hypothesis versions and 71 records (plus the seeds every first rebuild writes); at the tag that
   replay is refused (no raw provenance in rebuild, design §2.5), so without it such a vault could never be rebuilt.
   On a vault the predecessor already rebuilt it appends nothing. Its cost is one whole-vault replay at upgrade, as the
   predecessor's own activation.
2. **Item 7's "writes no raw rows"**: after the upgrade the first ordinary rebuild writes no provenance and no other raw
   row except relabelling each attempt's replay trace (`attempt_debug_payloads`, RAW_LEDGER) with the tag it replayed
   under; the second writes nothing raw. That relabel happens after every projection-activated tag and is not D8's.
3. **Certification rules** go beyond the design's text where it left them open: a grading row needs no payload unless
   its grader saw C4 history; copies and learner-text rows are certified by their origins; a model write needs every
   call whose output holds its text to have kept its prompt. A source dependency is never certified by payload
   (`legacy_source_payload_unproven`).
4. **Payload linkage is by content** (length then hash of a kept receipt's `input_text`), not by a stored receipt id:
   a physical request with the same bytes as its operation's root prompt is reported `exact`.
5. **Learner-text gap words** (`learner_text_gap` rows) are not captured by any producer, so at the tag they are held
   back with the other unaccounted producers (below the tag the switch could release them).

### Assertions changed

None weakened. Predecessor characterizations moved to the predecessor tag (`test_diagnosis_input_provenance.py`,
`test_diagnosis_input_provenance_landing.py`, the shared `world` fixture), assertions unchanged. The payload test's
first expectation (nested requests always missing) was wrong for content-linked bytes and was corrected to "exact
exactly where a kept receipt holds the bytes" (deviation 4).

### Fail-first evidence (this part)

| Behaviour | Before the fix | After |
|---|---|---|
| Release at the tag (`test_capture_backed_release.py`) | 3 failed, 2 passed (F3 and an inline record released with the switch on; a captured diagnosis held with it off) | 5 passed |
| Certification matrix (`test_legacy_capture_certification.py`) | collection error: no certifier | 13 passed |
| Activation (`test_capture_tag_activation.py`, part 5's placeholder row put back) | 3 failed, 2 passed | 5 passed |
| Packet payload states (`test_capture_payload_states.py`, previous store) | 6 failed | 6 passed |
| Regrade paid recovery (`test_regrade_paid_recovery.py`, previous regrade) | 1 failed (paid twice) | 1 passed |
| Paid-run draft identity (D8-28) | `test_answer_door_sessions.py`: 2 failed (TypeError) | passed |
| Reading-less saved draft (D8-29) | `test_generated_content_checkpoint.py`: 1 failed | passed |
| Non-stuck reader sources (D8-30) | `test_notes_c2b_review5.py`: 1 failed | passed |
| Leaked capture patch (D8-24) | 3 failed at -n 4, passed serially | passed at -n 4 |
| Journey harness order (D8-25) | `recurrence_judge`: reference differs | passed |

### Verification run

Every command ran inside `systemd-run --user --scope -p MemoryMax=5G -p MemorySwapMax=1G` through an `env -i`
wrapper (empty HOME, CODEX_HOME and config dir), with explicit file lists.

- Affected tests against `bbecc8da7b` (`scripts/affected_tests.py`; the fixture, its README and the migration left out
  as inputs): 1,586 files in 16 chunks of 100 at -n 4 behind the full-suite lock: **33,826 passed, 38 failed,
  109 skipped, 7 xfailed**. Every failure was triaged: 14 golden/registration expectations (goldens regenerated by
  their writers, four migration tests and four table-set guards registered), 10 predecessor-shaped checks pinned to the
  predecessor, 3 head-fixture replays ported to `head_vault_at_latest`, 5 product defects fixed (D8-28 to D8-30, the
  SQL-owner registration, the contract's source modules), and one hang (below). All 33 files with a failure were rerun
  after the fixes: **560 passed** (then the widening file again: 4 passed).
- One test, `test_rospeed_watcher.py::test_a_writer_closing_before_the_watcher_leaves_only_its_own_frames`, spun a
  worker at full CPU for over 20 minutes in its 100-file chunk; I killed that worker (it then counts as one failure).
  Alone it passes in 4 s, and with its file and `test_rospeed2_section_map.py` at -n 4, 19 passed in 6 s. Not
  reproduced; nothing in D8 touches the watcher. Reported, not fixed.
- The D8 gate (pins, retired identities, defaults golden, CLI snapshot, structure ratchets, table roles, replay
  completeness, rebuild orchestrator, migrations, upgrades, attempt facts, every capture/provenance/grading/regrade/
  text-gap/doctor file, tracked fixtures, public-tip guards: 50 files at -n 4): **1,914 passed, 1 failed, 1 skipped,
  2 xfailed**. The failure is the structure ratchet (below). Architecture, test layout and the three writer-fence
  files at -n 2: **92 passed**. `test_upgrades.py` with doctor, rebuild-orchestrator and fence files: 946 passed.
- Identity pins: exactly the nine tag-reading pins moved (as at the previous tag); no other pin.
- `ruff check src tests`: clean. `lint-imports --no-cache`: 55 kept, 0 broken.

### Structure ratchet: a rise, with its reason

`largest_import_component` is 89 against the golden's 86. The draft had made it 139: `copy_capture` imported the gap
reader's `enabled` wrapper, an edge that joined the causal-attribution and gap-pipeline cycles; it now asks
`learnloop.input_capture` (commit "deterministic copies ask the shared boundary"). The remaining +3 are the three
capture adapters (`attempts/input_capture.py`, `diagnosis/split/capture.py`, `diagnosis/text_gaps/capture.py`): each
is called by producers already in that cycle and renders those producers' prompts (blind/joint grading prompts, the
diagnosis prompt, the reader and drafter prompts). Taking them out means passing each renderer in from its caller;
not done here. The golden was not rewritten (the brief forbids `--write`).

### Not run or not verified

- Owner-lane copies: none exist under this worktree's `fixtures-local`; none were made or searched for. The upgrade
  walk on owner copies, the shadow comparison and the capture size/latency census are the orchestrator gate's.
- Socket, browser and live-provider tests were not selected; no model or network call was made.
- The full suite as such was not run (the orchestrator runs it at landing); the affected set above reached nearly every test file because `algorithm_versions.py` changed.
- Item 6 tails listed in the table above.

## Review fix round (2026-12-04, Opus)

Answers the adversarial review of part 6 (verdict: do not land; four blockers, one major, one minor). Base
`12448eca08`; each fix is its own commit on `refactor/d8-provenance`. Every finding was verified in the code before it
was fixed; none was refuted.

### Per finding

| Finding | Outcome | Where | Fail-first |
|---|---|---|---|
| 1. Historical certification (blocker) | fixed (D8-32) | `db/stores/legacy_captures.py` rewritten; `ops/upgrades.py` no longer passes today's titles | `tests/test_legacy_capture_certification.py`: 15 of 27 failed against the previous certifier, among them the review's two cases (the renamed topic's original title quoted in the learner's words, for a diagnosis and for a gap reading) and the unrelated-output case; `tests/test_capture_tag_activation.py::test_a_renamed_topic_s_original_title_quoted_in_the_learner_s_words_certifies_nothing` released the statement through `upgrade` before and withholds it now |
| 2. Phone/workbench retry (blocker) | fixed (D8-33) | `attempts/input_capture.py` (`_grading_identity`, `first_admission`, `restore_live`) | `tests/test_paid_grade_door_retries.py`: both doors raised "paid grading inputs changed" on the retry |
| 3. Rejected grade occupying the checkpoint (blocker) | fixed (D8-34) | `attempts/input_capture.reject_run`, called on a domain-invalid grade in `_complete_blind_graded_attempt` | `tests/test_rejected_grade_retry.py`: the TUI's retry of the same submission failed again under the previous code |
| 4. Doors that pay twice (blocker 5, and part 6's item-6 tails) | fixed for the CLI attempt, the teach-back finish and the vault-door regrade (D8-35); the exam-answer doors recorded (D8-38) | `cli/app.py` (`--submission-id`, `_attempt_submission_id`, `_report_paid_grade`), `attempts/regrade.py` + `attempts/input_capture.py` (`restore_proposal`, `save_regrade_proposal`), `tutor/teach_back.py` (`_paid_grade_key`) | `tests/test_paid_grade_door_retries.py::test_a_failed_cli_attempt_...` (nothing to resume before), `tests/test_teach_back_paid_grade_recovery.py` (both paid twice before) |
| 5. Copies of certified legacy text (major 4) | fixed (D8-36) | `input_captures.origin_selections` (the one resolver), `diagnosis/copy_capture.py`, `write_provenance.carry_captures`; a legacy capture keeps its verdict in one selectable fragment and, when certified, names the items and topics it proved | `tests/test_capture_copies.py`: the four new cases (promotion and same-text version, certified and incomplete history) all failed before |
| 6. Equal-length payload test (minor) | fixed (D8-37) | `tests/test_capture_payload_states.py` (`SVD` to `QRD`) | with both hash comparisons removed from `packet_detail`, the old test still passed and the new one fails |
| 7. Predecessor walk and activation cost | run (below) | | |
| 8. Draft repair for non-reader sources | left recorded (D8-39): it needs each source's owner and a race matrix, not a small extension of the reader-owned repair | | |

Two judgments to read: (a) the rejected-grade transition does not retry inside the call (no new count): the
response is kept under `captured-live-grade-rejected:<request>`, the submission is freed, the call raises
`AttemptValidationError` as before the tag, and the caller's own retry asks again, under a new request and capture.
Nothing bounds how often a client retries a deterministic domain-invalid grade: each retry pays and is refused, as
before D8 (corrected in the second review fix round, which adds no limit). (b) The CLI names a submission (`cli:<ulid>`) only at the tag; below it nothing is kept, so nothing
changes there. `--submission-id` is a compatible addition (`tests/cli_surface.json` unchanged).

### Certification rules after the round

The rule is "when in doubt, incomplete". A pre-tag write is certified only as follows; every other case is frozen
incomplete with its labels, the original row kept verbatim, and no current row (no title, no contract) is read in
place of a historical one.

- **Model writes** (diagnosis/diagnoser, candidate/gap_reader, learning_object/prerequisite_drafter). Exactly one
  completed root call of the producer's own purpose and owner kind, whose owner is the one the write's row names (the
  diagnosis's attempt; the learner text a gap row targeting the candidate, or creating the topic, was read from), and
  whose output field the writer stored (`analysis_md`; `belief_statement` space-collapsed; `learning_object_title`
  stripped) hashes to the row's text. None: `legacy_payload_missing`; two: `legacy_producing_call_ambiguous`; no kept
  prompt: `legacy_payload_missing`. The prompt must parse as that producer's structure (its title line, its JSON body),
  else `legacy_payload_unparsed`. A snapshot diagnosis read a workspace no prompt keeps:
  `legacy_snapshot_workspace_unretained`.
- **Names.** A generated topic (one with a `learning_object` row) is proven only in a title field bound to it: the
  diagnosis prompt's neighbourhood entry carrying its id; the gap reader's `context.learning_objects` and the
  drafter's `asking_learning_objective.title` only when the write names exactly one topic and the field shows exactly
  one title. The title shown must be the text of one of the topic's certified rows. A string elsewhere in the prompt
  (the learner's answer) proves nothing. An authored topic's name is vault text (rule (a)), as before.
- **Revisions.** Each claimed contract's statement (or the statement with its frozen method's instruction) in the
  question field of that attempt's own rendered object (the diagnosis's `attempt_id`/`item_prompt` objects; the gap
  reader's and drafter's single `item_prompt` when the write read one answer), and the key in that object's
  `reference_solution` for an item whose solution it read. Every item read must be proven so. C4 history:
  incomplete, as before.
- **Grading rows** (the three "where the design was silent", re-examined). Certified only when the grade's own
  `grading_evidence` rows, written in its transaction, pin the contract the row claims for an item the row names, and
  the grader was shown no other answer (an extra answer in the record or a C4 receipt: incomplete). No grader prompt
  names a topic, so a grading row proves no name and needs none.
- **Copies.** Certified only when every origin is and the copy's text is bound to one: equal to an origin's text, or
  a string of the output of the one call that certified a model origin; else `legacy_copy_text_unbound`.
- **Learner text** (`learner_text_gap` rows): incomplete (`legacy_learner_text_context_unproven`): what the words were
  written beside is in no retained payload. At the tag these rows were already held back (part 6, deviation 5).
- **Sources** and **tutor questions**: never certified by a payload (`legacy_source_payload_unproven`,
  `legacy_question_unproven`), now for every kind of write, not only model writes.

On the migration-head fixture the counts are unchanged by the round: before and after, 0 historical writes
certified, 71 frozen incomplete (the hypotheses the predecessor's replay appends, whose graders were never recorded:
`legacy_record_incomplete`, `legacy_origin_unproven`, `legacy_copy_text_unbound`), and 6 `no_context_recorded`
inventory rows. A real predecessor diagnosis (split vault at the predecessor, `ProvenanceFake`) is still certified
whole: its grading, its diagnosis and both materialized causes.

### Grading doors

| Door | Operation identity | Checkpoints before publication (at the tag) | Recovery tested through the door |
|---|---|---|---|
| Sidecar practice submit (desktop) | the client's submission id (or `probe:<presentation>`) | yes: the paid response is retained, released if validation rejects it | through `submit_attempt` (the phone's test drives the same handler); the core path in `test_grading_capture.py::test_paid_grade_survives_interrupted_publication` |
| Phone | the client's submission id | yes | `test_paid_grade_door_retries.py` (rollback, retry with a later latency, no second call) |
| Workbench | the workbench submission's id | yes | `test_paid_grade_door_retries.py` |
| TUI | the practice screen's submission id | yes | `test_rejected_grade_retry.py` (a rejected grade, then a valid retry of the same submission); a failed publication through the TUI is not tested separately (same core path) |
| CLI `learnloop attempt` | `cli:<ulid>` at the tag, or `--submission-id` | yes; a failed recording prints how to resume | `test_paid_grade_door_retries.py::test_a_failed_cli_attempt_...` |
| Exam answer (CLI, sidecar) | the sitting and item (the answer row) | no (D8-38, as before D8) | no |
| Inline check | `IA.attempt_submission_key` through the practice handler | yes (the practice handler) | not separately |
| Teacher lesson check | the attempt, item and answer text | yes (since its own landing) | its own tests |
| Regrade, blind (practice door) | the attempt, its grading epoch and purpose | yes: the validated run | `test_regrade_paid_recovery.py` |
| Regrade, non-blind (vault door: teach-back) | the same key | yes: the validated proposal | `test_teach_back_paid_grade_recovery.py` |
| Teach-back finish | the conversation id, the transcript and asked criteria | yes: the validated proposal | `test_teach_back_paid_grade_recovery.py` (`finish_teach_back`, which the sidecar's finish calls) |
| Offline review | the run, purpose and attempt | yes: the validated review row | `test_offline_grading_capture.py` |

A sidecar submit whose client sends no submission id has no identity a retry could name (D8-38).

### Activation cost and the predecessor walk

On the migration-head fixture (put at the predecessor, then `upgrade` to the tag; three runs, the same each time):
0.52 s in all, of which the predecessor's whole-vault replay 0.20 s, the freeze 0.016 s and the projection 0.002 s
(the rest is the upgrade's own migration and copy work). Rows added: 71 `causal_hypotheses` and 71
`text_write_provenance` (the replay), 77 `diagnosis_input_captures` (71 frozen writes, 6 inventory rows). The upgrade
tests' predecessor matrix (`tests/test_upgrades.py`, every supported predecessor to the tag) ran in the verification
below. No owner vault was looked for or used.

### Verification

Every command ran inside `systemd-run --user --scope -p MemoryMax=5G -p MemorySwapMax=1G` through an `env -i` wrapper
(empty HOME, CODEX_HOME and config dir), with explicit file lists; no model or network call was made.

- **Targeted D8 gate** (186 files: capture, provenance, legacy, grading, regrade, teach-back, upgrade, migration,
  fixture, table roles, rebuild, doctor, identity pins, defaults, goldens, attempt facts, answer doors, TUI practice,
  stuck prompt, retired identities, CLI surface) at -n 4: 3,256 passed, 3 failed, 14 skipped, 2 xfailed. The three
  failures were the grade-application and diagnosis-journey goldens, which record the paid-grade checkpoint: after
  keeping a whole origin capture whole (so at-tag copy captures keep their bytes) the only difference left was the
  checkpoint's new shape (`state`, `grading`, `admitted_at` in place of `draft`), and both goldens were regenerated
  by their writers. Identity pins: no pin moved.
- **Affected tests against origin/main** (`scripts/affected_tests.py` with the fixture, its README and the migration
  left out as inputs) name the whole suite (`pyproject.toml` and `tests/helpers.py` changed on the branch): all 1,688
  test files in 17 chunks of 100 at -n 4 behind the full-suite lock: **35,990 passed, 2 failed, 130 skipped,
  43 xfailed**. The failures: `test_notebook_isolation.py` (the notebook-isolation import contract did not name
  `learnloop.input_capture`, the root module an earlier part added; fixed in `pyproject.toml`, then that file,
  `test_architecture.py` and `test_test_layout.py` at -n 2: 25 passed) and `test_structure_ratchets.py` (D8-40,
  identical at the branch tip). Chunks 00 to 08 ran before the contract fix; it touches only import contracts.
- **Structure ratchets**: every number is the same as at `12448eca08` (measured on a `git archive` copy), except
  golden JSON lines, down 57; the largest import component stays at 89.
- `ruff check`: clean. `lint-imports --no-cache`: 55 kept, 0 broken. `scripts/check_gate_partition.py`: 36,165
  collected, landing 36,099 + arc close 66.
- Vault references regenerated after the last source commit; a second run changed nothing; the four validators
  passed.

### Not run or not verified

- Owner-lane copies and owner-scale activation cost: none made or looked for; the census above is the head fixture's.
- The upgrade's death-point and predecessor walks ran only as `tests/test_upgrades.py` runs them (in the gate).
- A failed publication through the TUI and the desktop's own RPC (the phone test drives the same `submit_attempt`
  handler), and the inline-check door, are not tested separately.
- The exam-answer doors (D8-38) and the non-reader draft repair (D8-39) are open.


## Structure cleanup (2026-12-04)

Working-tree cleanup from `a96b2e5e63729188cd2828c31ca710ba107bba6c`; no commits or golden regeneration.

| Measure | Before | After |
|---|---:|---:|
| Private patch sites | 482 | 467 |
| Modules in an import cycle | 226 | 221 |
| Largest import component | 89 | 86 |
| `attempts/attempts.py` lines | 5,996 | 5,977 |
| Root modules (both counters) | 38 | 37 |
| Golden JSON lines | 322,957 | 322,957 |

1. Replaced the 15 private module patch sites introduced in changed tests with public persistence seams; the
   offline fake's private diagnosis patches now use `complete`. Older private patches in unchanged test functions
   were audited and left alone. The nested-history fixture suppresses receipt insertion through the public
   repository method: receipts are append-only. No behaviour assertion was weakened. The one changed setup
   assertion checks the nonempty statement passed to `append_causal_hypothesis`, instead of the nonempty private
   specification list; replay refusal and the full before/after row snapshot remain unchanged.
2. Callers supply renderers and the diagnosis outcome constructor. Grading restoration lives with grading
   support. A separate two-store cycle also contributed two modules: shared provenance values, decoding and the
   replay guard moved to `db/stores/provenance_records.py`, re-exported from `write_provenance`. All 12 moved
   class/function ASTs match the original; grading prompt selection matches apart from its function name.
   D8-31 is closed; the largest-component ceiling is back to 86 and its temporary D8 comment is removed.
3. Moved paid-run acquisition, publication binding and repeated attempt-id recovery into the grading capture
   adapter, with the same call order and injected producer functions.
4. Moved the shared capture module byte-for-byte to `ai/input_capture.py`; updated imports and removed the two
   redundant root entries from the contracts, whose existing `learnloop.ai` entries cover it. The AI package's
   existing dependency direction accommodates storage; placing this module in `db` introduced a forbidden
   `db -> ai` package cycle. No import-contract exception was added.
5. JSON growth against `origin/main`: `tests/fixtures/diagnosis_journey_golden.json` 104,712 to 118,794
   (**+14,082**), `tests/goldens/grade_application/history.json` 43,737 to 43,756 (**+19**), and
   `tests/goldens/joint_grading_builder.json` 1,253 to 1,279 (**+26**). Total **+14,127**; the CLI surface and
   placement stored misses changed content but grew zero lines. JSON files and the 308,830 ceiling remain untouched.

The all-source measure includes both new, unstaged modules: the ordinary ratchet reads tracked files only, so
it alone cannot verify an unstaged move. The changed-function AST audit found zero remaining private patch sites
in D8-added or D8-modified test functions.

Validation used the required empty-environment venv prefix, one pytest command at a time, always `-q -n 1
-p no:cacheprovider`. Completed intermediate runs: the race-fixture diagnosis was **4 failed, 11 passed** (an
invalid attempt to delete append-only fixture receipts, corrected to the public insertion seam); the corrected
race/architecture/layout/identity/structure check was **409 passed, 1 failed** (then root counts and JSON only);
the 47-file batch was **1,791 passed, 1 failed** (JSON only). The first `db` placement kept 54 import contracts and
broke one package-cycle contract; the final `ai` placement keeps **55, with 0 broken**. Ruff passes.

Three earlier batches were interrupted at the HTTP client, TUI and MCP client hangs respectively; none emitted a
completed pytest summary. Their progress markers were respectively 376 dots/9 failures/40 errors, 488 dots/5
failures, and 1,784 dots/5 failures. These are partial observations, not completed-suite counts. Later batches used
changed code and narrower explicit file lists. Not runnable here: `test_capture_desktop.py` and
`test_capture_route_recovery.py` (fake HTTP servers), `test_mobile_capture.py` (HTTP client fixture),
`test_rejected_grade_retry.py` (headless TUI hang), and `test_diagnosis_input_provenance_landing.py` (async MCP
client hang). This prevented complete per-step batches; the initial wildcard selection reached unsupported
fixtures before they were excluded. No assertion was relaxed to accommodate the sandbox.

Final validation: **1,817 passed, 1 failed in 447.15 s**. The sole failure is `golden_json_lines` (322,957 versus
308,830); every other structure number, architecture/layout checks, identity pins, capture/retry/provenance tests,
upgrade matrix and all three persisted-output golden comparisons pass. Identity pins and all JSON golden bytes
remain unchanged. `lint-imports --no-cache`: **55 kept, 0 broken**; `ruff check`: **All checks passed!**;
`git diff --check`: clean. The exact expanded pytest command (50 explicit files; no golden-writing variables):


```sh
env -i PATH="$PWD/.venv/bin:$PATH" HOME="$PWD/.codex-scratch/home" \
  CODEX_HOME="$PWD/.codex-scratch/codex" LEARNLOOP_CONFIG_DIR="$PWD/.codex-scratch/cfg" \
  LANG=C.UTF-8 TMPDIR="$PWD/.codex-scratch/tmp" \
  python -m pytest -q -n 1 -p no:cacheprovider \
  tests/test_structure_ratchets.py tests/test_architecture.py tests/test_test_layout.py \
  tests/test_capture_backed_release.py tests/test_capture_copies.py tests/test_capture_domain.py \
  tests/test_capture_originals_race.py tests/test_capture_payload_states.py tests/test_capture_tag_activation.py \
  tests/test_capture_transport.py tests/test_data_capture_a1_prefilter.py tests/test_data_capture_a2_measurement.py \
  tests/test_data_capture_a3_time_metric.py tests/test_data_capture_a4_delayed_completion.py tests/test_data_capture_a5_not_ready_floor.py \
  tests/test_data_capture_a6_delayed_pick.py tests/test_data_capture_codex_rereview.py tests/test_data_capture_codex_review.py \
  tests/test_data_capture_landing_review.py tests/test_data_capture_migration.py tests/test_data_capture_phone.py \
  tests/test_data_capture_report.py tests/test_data_capture_successor.py tests/test_gap_capture_publication.py \
  tests/test_gap_drafter_capture.py tests/test_gap_reader_capture.py tests/test_grade_curves_capture_integrity.py \
  tests/test_grading_capture.py tests/test_input_capture_context.py tests/test_input_capture_migration.py \
  tests/test_input_capture_rebuild.py tests/test_input_capture_store.py tests/test_input_capture_successor.py \
  tests/test_legacy_capture_certification.py tests/test_offline_grading_capture.py tests/test_owner_capture_1025.py \
  tests/test_project_capture.py tests/test_re0_capture.py tests/test_reader_capture.py \
  tests/test_split_diagnosis_capture.py tests/test_paid_grade_door_retries.py tests/test_teach_back_paid_grade_recovery.py \
  tests/test_upgrades.py tests/test_identity_pins.py tests/test_regrade_paid_recovery.py \
  tests/test_diagnosis_input_provenance.py tests/test_notebook_isolation.py tests/test_diagnosis_journey_golden.py \
  tests/test_grade_application_golden.py tests/test_joint_grading_builder.py
```

## Second review fix round (2026-12-04, Opus)

The second adversarial review (`1bcef36762`: do not land; four blockers, one major) found blockers in the same two
parts as the first. Both parts are redesigned rather than patched again: paid-result recovery is one mechanism for
every grading door, and historical certification is field-bound or incomplete, rule by rule.

### Paid-result recovery: one mechanism (`attempts/paid_results.py`)

Every finding in this class came from each door having its own checkpoint key, its own comparison and its own idea of
what publication needs. Now every grading door keeps its paid result through one module:

- **Key**: `paid-result:<door>:<operation>:<request hash>:<paid id>`. The operation is what the door's retry names
  (a submission, the regrade of one grading epoch, a conversation's finish, a lesson check's attempt, an offline
  run's answer). The request hash (`paid_results.request_hash`, rendered for grading by `grading_support.grading_request`)
  covers the complete request: the prompt bytes (question, answer, rubric texts and points, key, method rules), the
  output schema, the sample count, the model route and the revision identities (tag, contract). The paid id is minted
  per paid call, so no two calls ever share a key: there is no `ON CONFLICT DO NOTHING` collision left.
- **Content**: the result (the run or proposal, and the request capture it was paid under), the ids the door minted
  for it (`binding`: the attempt, the run), the first admission's evidence (`admission`: latency, active seconds, the
  admission stamp), and `observed_at`, the instant the door validated it.
- **States**: `retained` (paid, not yet validated: evidence, not restorable), `validated` (awaiting publication: the
  only restorable state), `rejected` (the door's validation refused it: evidence), `published` (set in the
  publication's own transaction, so a committed result is never restored again), `superseded` (a retry found the
  operation's request changed: evidence, never restored). Transitions compare and swap the stored row.
- **Restore** (`paid_results.restorable`): for each of the operation's rows, the door renders the request it would
  send now for that row's binding; a validated row whose hash matches is restored, a row whose request changed is
  marked superseded and the retry pays once for the new request, kept under its own key. A second interruption then
  restores the new result.
- (Withdrawn by the third fix round below: a restored result now supplies only the model's output.)
- **Publication of a restored result** publishes the first admission's evidence: the attempt's latency, active
  seconds and admission stamp are the first try's; it is observed at `observed_at` (`paid_results.publication_clock`),
  the instant an uninterrupted publication would have observed it, with `received_at` set to the retry's instant and
  the reveal window bounded at the observation, exactly as the ledger's other writers whose `created_at` is not their
  write time (exam seeding). When an attempt was already observed after `observed_at`, the result is observed at the
  retry instead: the ledger is ordered by occurrence time, and a grade dated before an attempt already applied would
  replay before it while live applied it after. The hint fold is refolded in the attempt's transaction, on purpose,
  as for every submit: that is the one intentional difference from an uninterrupted publication.

What was deleted: the per-door checkpoints and their comparisons. `attempts/input_capture.py` lost
`_grading_identity`, `_admitted_at`, `live_checkpoint`, `first_admission`, `restored_request`, `_run_values`,
`_live_key`, `save_run`, `reject_run`, `regrade_key`, `saved_regrade`, `save_regrade`, `save_regrade_proposal`,
`live_run` and `live_identity`; `attempts/grading_support.py` lost `restore_live`, `restore_run` and
`restore_proposal`; `tutor/teach_back.py` lost `TEACH_BACK_GRADE_PURPOSE` and `_paid_grade_key`; the regrade's
epoch key and the CLI's `captured-live-grade:` lookup went with them. `attempts.py`'s two model-graded doors share
one start (`_start_blind_grading`), 19 lines shorter than before the round. The door adapters are in two places:
`attempts/paid_grades.py` names each door's operation, route, revisions and first admission and checks that a
restored request capture belongs to the same attempt and request; the request hash, the restore of a run and the
practice door's start and run live beside the renderers in `attempts/grading_support.py` (`grading_request`,
`find_paid`, `keep_paid`, `restored_run`, `practice_start`, `practice_run`), which is already in the attempt step's
import component, so `paid_grades` stays out of it (in one module the ratchet counted it in the component).

There is no bound on a client retrying a deterministic domain-invalid grade: each retry pays and is refused again, as
before D8. No hand-set limit is added. (The first round's record called this "the bounded transition"; it is not
bounded.)

A checkpoint written by an earlier commit of this branch (the review's major: `12448eca08`'s `draft` shape) is out of
scope: that shape never shipped, and no vault holds one. A checkpoint origin/main's code wrote below the tag (the
teacher's `lesson_answer_grade:` key) is still read exactly as origin/main reads it, at the tag too; below the tag
every door keeps exactly what origin/main keeps (nothing, except that key).

#### Doors

| Door | Operation | Tested through the door, published rows asserted |
|---|---|---|
| Desktop practice submit (core of every submit) | the submission id | `test_paid_result_recovery.py`: unchanged retry (one paid call; latency, active seconds, `created_at` at the first validation and `received_at` at the retry published); the dating rule when an attempt was observed in between; a rubric criterion's text edited under the same ids (old superseded, one new payment, a second interruption recovers the new result without a third); a refused response then a valid retry (the published request is the retry's) |
| Phone | the client's submission id | `test_paid_grade_door_retries.py`: the 60 s then 75 s case publishes 60 (and the first active time), one paid call, the first request published |
| Workbench | the workbench submission | `test_paid_grade_door_retries.py`: one paid call, the first request published |
| TUI | the practice screen's submission | `test_rejected_grade_retry.py`: a refused grade then the retry's, through the screen; published request is the retry's |
| CLI `learnloop attempt` | `cli:<ulid>` or `--submission-id` | `test_paid_grade_door_retries.py`: the failed command names its submission; the resumed one pays nothing and publishes the first request |
| Inline check | the practice handler's submission key | not separately: it is the practice handler's submit (the phone's test drives the same handler) |
| Teacher lesson check (and probe) | the answer's attempt | `test_paid_result_recovery.py`: the same check answered again pays nothing; a rubric edit is a new request (old superseded). Publication is marked in `record_answered_check`'s and the probe's transactions; the lesson service's publication itself is not driven here |
| Regrade, blind (practice door) | attempt, purpose, grading epoch | `test_paid_result_recovery.py`: two interrupted publications across a rubric edit, the third recovers the new grade without a third payment, its evidence dated at its first validation; `test_regrade_paid_recovery.py` |
| Regrade, non-blind (vault door: teach-back) | the same | `test_teach_back_paid_grade_recovery.py`: one paid call, new evidence published, the row published |
| Teach-back finish | the conversation id | `test_teach_back_paid_grade_recovery.py`: unchanged retry publishes the first finish's latency; edited criterion texts under the same ids never record the old grade, pay once, and a second failed recording recovers the new one |
| Offline review | the run's purpose and answer | `test_paid_result_recovery.py`: the grade row's write fails, the rerun restores the kept grade without paying and marks it published |
| Exam answer (CLI, sidecar), sidecar submit without a submission id | none | as recorded (D8-38): nothing kept, as before D8 |

### Historical certification: field-bound or incomplete

`_shows_revision` now compares every contract-bearing field the contract retains, whole, against the attempt's one
rendered object; copies are bound to an origin's own stored text only; an authored topic's shown title is bound to
no retained revision. Every rule, with the proof it requires and the test that fails when the proof is weakened:

| Rule | Field-bound proof it requires | Test that fails when the proof is weakened |
|---|---|---|
| Model write: its producing call | exactly one completed root call of the producer's purpose and owner kind, owned by the owner the write's row names, whose stored output field (`analysis_md`, `belief_statement` collapsed, `learning_object_title` stripped) hashes to the row's text; a kept prompt that parses as that producer's structure | `test_legacy_capture_certification.py`: `test_a_missing_partial_or_unbound_payload_leaves_the_write_labelled_incomplete` (missing, withheld, trimmed, two calls, another attempt's call, the text only in another field, snapshot), `test_an_unrelated_retained_output_never_supplies_a_missing_call_s_evidence` |
| Generated topic's name | the topic's entry in the producer's title field (the diagnosis's neighbourhood entry with its id; the reader's or drafter's single title only when the write names one topic), whose title is the text of one of the topic's certified rows | `test_a_generated_topic_s_name_is_proven_only_in_its_title_field_under_a_certified_title` (renamed, quoted in the answer, the drafter's call missing, the drafter read an answer), `test_a_gap_reading_proves_the_name_only_in_its_context_s_title_field` |
| Authored topic's name | none exists (vault text keeps no history): incomplete | `test_a_write_naming_an_authored_topic_is_incomplete_whatever_title_its_prompt_shows`; `test_capture_tag_activation.py::test_live_history_naming_authored_topics_is_frozen_incomplete_once_and_withheld_at_the_tag` |
| Contract revision read | the attempt's one rendered object (more than one: incomplete) shows the question as presented (the statement, then the required method's exact instruction, rendered by the vault's own renderer), the key, and every rubric criterion's id, points and text equal to the contract's; a contract with fatal errors (no producer's prompt shows them) or a field the object does not show (the gap reader's and drafter's question alone) is never established | `test_a_contract_revision_is_established_only_by_every_field_it_retains_shown_whole` (another rubric under the same ids, the rubric not shown, another method, the bare question, fatal errors), `test_a_contract_claim_is_certified_only_when_its_attempt_s_question_field_shows_that_revision`, the reader and drafter cases above |
| Item revision | every item the write read proven by one of its answers' revisions | the same contract tests (`legacy_item_revision_unproven`) |
| Grading row | its own evidence rows pin exactly the contract it claims (one pin; two pins, a regrade under another revision, establish nothing), for an item the row names, and its grader was shown no other answer | `test_a_grading_row_is_certified_by_its_own_evidence_rows_pin` (pinned elsewhere, pinned twice, history) |
| C4 history answer | none: incomplete | `test_a_c4_history_answer_is_never_certified_even_with_a_payload` |
| Copy | every origin certified, and the copy's text hash equal to one origin row's own stored text hash (words elsewhere in a producing call's output are bound to no field the copy came from) | `test_a_copy_is_certified_only_when_its_words_are_a_proven_origin_s_own_text`; `test_capture_copies.py` (the predecessor's materialized causes are now incomplete, `legacy_copy_text_unbound`) |
| Learner text, sources, tutor questions, snapshot diagnoses | none: incomplete | `test_a_learner_text_and_a_source_are_never_certified_by_origin_or_payload`, the snapshot case above |

On the migration-head fixture the counts are unchanged: 0 historical writes certified, 71 frozen incomplete, 6
`no_context_recorded` inventory rows. A real predecessor diagnosis (split vault at the predecessor, `ProvenanceFake`)
is no longer certified: its producing call and its graded revision are proven (question, key and rubric shown whole),
but it names authored topics, and its materialized causes' words are not its own text. Only its grading row is
certified.

### Fail-first evidence

Probes run against `1bcef36762` (a `git archive` copy, the new helpers beside it; never committed): the unchanged
retry published `(75, 40)` at the retry's instant instead of `(60, 30)` at the first validation; the phone published
75 instead of 60; the retry after a rubric edit raised "paid grading request changed; live repair required"; the
regrade interrupted twice across a rubric edit paid 4 calls instead of 2; the teach-back finish after its criteria's
text changed restored the stale grade (1 grading call, not 2). The certification tests certified, at that tip,
another rubric, the rubric not shown, another method, the bare question, a contract with fatal errors, a write
naming an authored topic, a copy whose words are only in the call's output, and a grading row with two pins.

### Verification

Every command ran inside `systemd-run --user --scope -p MemoryMax=5G -p MemorySwapMax=1G` through an `env -i`
wrapper (empty HOME, CODEX_HOME and config dir), with explicit file lists; no model or network call was made.

- **Targeted gate while iterating** (273 files: capture, provenance, legacy, grading, regrade, teach-back, attempts,
  practice, phone, workbench, TUI, CLI, lesson, teacher, offline, upgrade, migration, fixture, rebuild, doctor,
  identity pins, defaults, goldens, attempt facts, notebook isolation, stuck) at -n 4: 4,240 passed, 4 failed (the
  two goldens recording the checkpoint rows, regenerated by their writers; the identity scan naming the new request
  hash, pinned as `D8-paid-result`; no existing pin moved).
- **Affected tests against origin/main** (`scripts/affected_tests.py`, the fixture, its README and the migration
  left out as inputs) name the whole suite (`tests/helpers.py` changed on the branch). All 1,689 test files in 17
  chunks of 100 at -n 4 behind the full-suite lock, on the final source: **36,012 passed, 0 failed, 130 skipped,
  43 xfailed**. An earlier full pass, before the last source commit, found two failures, both fixed:
  `test_diagnosis_pipeline.py::test_no_door_calls_the_joint_grading_operation` (failing since the structure cleanup
  moved `capture_prompt` into `grading_support`; the guard now names that module) and the structure ratchet, once
  `paid_grades.py` was tracked (the grading-aware functions moved into `grading_support`).
- **Structure ratchets** at the goldens: largest component 86, modules in a cycle 221, root modules 37, private
  patch sites 467, `attempts/attempts.py` 5,958 lines (19 under 5,977), golden JSON lines 322,398 (559 under
  322,957; the golden is not lowered here, as instructed).
- `ruff check`: clean. `lint-imports --no-cache`: 55 kept, 0 broken (the tutor reaches the mechanism through
  `attempts.attempts`, an edge the frozen inventory already holds). `scripts/check_gate_partition.py`: 36,185
  collected, landing 36,119 + arc close 66.
- Vault references regenerated after the last source commit; a second run changed nothing; the four validators
  pass (the root `input_capture` module's stale note, left by the structure cleanup, removed).

### Not run or not verified

- Owner-lane copies and owner-scale activation: none made or looked for.
- The lesson service's own submit (it reaches `CK.grade_answer` and `record_answered_check`, both exercised) and
  the inline-check door are not driven separately; nor is a failed publication through the desktop's own RPC (the
  phone's test drives the same `submit_attempt` handler).
- Concurrency of two retries of one operation: transitions compare and swap, but no race test was written.
- A recovered grade dated at its first validation is placed in the ledger by its occurrence time, as exam seeding's
  are; when an attempt was already observed after that instant it is dated at the retry instead (tested), so no
  replay reorders it.

## Third review fix round (2026-12-04, Opus)

The third review (do not land) found the second round's backdating incomplete: a practice retry read later reveals
before restoring its clock, and lesson checks and probes backdated their evidence but not their attempt. The
orchestrator ruled to simplify instead: the mechanism exists so that an ordinary retry does not pay twice, and it
changes nothing else a retry stores compared with origin/main.

**Ruling applied.** A restored grade supplies only the model's validated output and its provenance (the paid call,
its request capture). Every clock and admission fact of the published attempt (submitted-at, latency, active
seconds, `received_at`, the observation instant, the reveal window, auto-priming, coldness, exposure, scheduling)
is computed at the retry exactly as origin/main computes it for a fresh submission. Accepted consequences: a retry
after the learner opened the answer is primed (conservative, as origin/main); the phone's 60 s then 75 s retry
publishes 75. The previous review's "recovered attempt stores retry timing" finding is withdrawn as a requirement,
and this review's first two blockers are gone by construction (practice, lesson check and probe follow one rule).
A restore still requires the identical rendered request, answer text included, so the grade belongs to the words
published.

**Deleted** (source +63 −116 lines across 8 files): `paid_results.publication_clock`, `Paid.admission`, the
`admission` and `observed_at` fields of the row (and their parameters on `retain`, `keep_validated`, `validated`,
`keep_paid`), `paid_grades.admission`, the first-admission draft rebuild in `grading_support.practice_run` (which
now returns `(run, captured, kept)`), the `reveal_window_bounded` parameter added to `complete_codex_graded_attempt`
(origin/main's signature again) and its two callers' arguments, the teach-back finish's admission and publication
clock, and the regrade's and lesson check's clock replacement. `attempts.py` is 5,953 lines.

**Request hash.** It now carries the generation settings the transport sends: `ai.transport.generation_settings`
(the profile's endpoint, reasoning effort, thinking and response format through `execution.model_settings`, and the
request's output budget, ceiling and requested effort), which `execute_structured_operation` builds its
`StructuredRequest` from, so the hash and the dispatch read one preparation. Nothing volatile enters. The
`D8-paid-result` pin moved with it (`--write`); no other pin moved. Judgment call: a per-call admission guard's own
output allowance (the CLI's metered route limit, set inside each sample's admission) is applied below the door, where
the hash is not rendered, so it is not in the hash; it comes from route configuration, not from the request.

**Ledger** (open, due with D8-38; origin/main pays again on both, and neither is an ordinary learner path): D8-43,
`learnloop probe-regrade` keeps no paid result; D8-44, with configured `sample_count` above 1 the run is retained
only after every sample, so a partial failure repays the earlier samples. D8-41's fix text now names this round.

**Tests.** The timing tests advance the clock at the retry and assert the published attempt and evidence carry the
retry's values with exactly one paid call (`test_paid_result_recovery.py`, the phone test, the teach-back finish
test, the regrade test); a reveal between the failure and the retry yields a primed attempt; a retry under another
reasoning effort pays once more and supersedes the kept grade. With `paid_results.restorable` made to restore
nothing, 14 of the 16 recovery tests fail (the two that pass are the refused-grade tests, which never restore); with
the generation settings left out of the hash, the effort test fails. The backdating test was deleted.

**Goldens.** The grade-application and diagnosis-journey goldens moved by their writers only: the paid-result row
lost `admission` and `observed_at`, and the regrade key's request hash moved with the settings.

**Verification** (every run in a 5 GB `systemd-run` scope through the `env -i` wrapper, explicit file lists; no
model or network call). `scripts/affected_tests.py --base origin/main` (the fixture, its README and the migration
left out as inputs) names the whole suite (`tests/helpers.py`): all 1,689 test files in 17 chunks of 100 at -n 4
behind the full-suite lock, on the final source: **36,013 passed, 0 failed, 130 skipped, 43 xfailed**.
`scripts/check_gate_partition.py`: 36,186 collected, landing 36,120 + arc close 66. `ruff check` clean;
`lint-imports --no-cache` 55 kept, 0 broken. Structure ratchets at or under the goldens: largest component 86,
modules in a cycle 221, root modules 37, private patch sites 467, `attempts.py` 5,953 lines, golden JSON lines
322,396. Identity pins: only `D8-paid-result.{plain,stuck}` moved. Vault references regenerated after the last
source commit; a second run changed nothing; the four validators pass.

**Not run or not verified.** Owner-lane copies; concurrent retries of one operation; the lesson service's own submit
and the desktop RPC are not driven separately (the phone's test drives the same handler); D8-38, D8-43 and D8-44
stay open.


## Merge and renumber (2026-12-04, Opus)

origin/main `ffe95eac68` merged into the branch (tip before: `7be0c4a681`). Since the branch's base main had landed
TE6 (tag `mvp-0.80`, migration 279: delayed checks held as exam items, the sealed store) and the workbench fixes
(`mvp-0.81`, no migration). This step's tag is now **`mvp-0.82`** and its migration **280**; main's 0.80 and 0.81 keep
their meaning, and main's `algorithm-mvp-0.80.md` is main's byte for byte (this step's record is
`algorithm-mvp-0.82.md`).

**Conflicts and resolutions.**
- `algorithm_versions.py`, `ops/upgrades.py`, `tests/test_upgrades.py`: the chain, the upgrade table and its test row
  put this step's tag after `NOT_RIGHT_NOW_ALGORITHM_VERSION`; the activation's predecessor is therefore mvp-0.81.
- `diagnosis/diagnostic_augmentation.py` (both imports kept) and `diagnosis/offline_review/runner.py` (main's held-item
  refusal around the diagnosis arm, with this step's capture owner passed inside it).
- 68 test files: chain-position pins (main's index plus one, the latest tag `mvp-0.82`) and the earlier migrations'
  "nothing else changed" sets (both `TE6_ADDED_OBJECTS` and `INPUT_CAPTURE_ADDED_OBJECTS`, and this step's altered
  table) merged by a token-level three-way merge of each conflicted hunk with its base; two sequences the merge
  joined wrongly were fixed by hand; ruff removed 31 imports the merge left unused.
- The ledger (main's rows, then the D8 section), generated vault notes (main's, then regenerated), the head fixture
  and its README (rebuilt, below), goldens (by their writers, below).
- This step's tests that named mvp-0.79 as the predecessor now name `NOT_RIGHT_NOW_ALGORITHM_VERSION`.

**After the merge.** The assessment-hold census counted `grading_support.py` as a module that renders the grader's
request from a vault item, and `regrade.py` as one that sends a prompt (a call named `run_values` reads as a typed
client's `run_*` role). The vault door's request context moved to `attempts/grading.py` (`vault_request_context`,
beside `request_vault_grading_proposal`, the grader itself), and `run_values` is `serialized_run`. The probe-hold
test's latest tag is mvp-0.82.

**Interactions.**
- (a) TE6's held items: the hold is decided by the door before the grading core runs (`submit_attempt_on` refuses a
  held item's self-grade and, with no grader, answers `grading_unavailable_held`; `complete_self_graded_attempt`
  refuses a held item), and a paid-result restore happens only inside the grading core, after those checks, so a
  retry takes the same path as a fresh submission. A restored grade is published exactly as a fresh one. Captures
  store hashes and sizes of what was read, never its text; a paid-result row keeps the request it paid for (its
  capture, with the rendered prompt) in `model_work_checkpoints`, read only by `attempts/paid_results.py` (and the
  CLI's "awaiting" check), never by a learner door, and the same bytes were already in the call's receipt. The
  lesson check's row keeps only the validated proposal. Both hold censuses pass; no census row was needed.
- (b) The 0.81 deferral (`practice.defer_not_now`) calls no model: it has no paid door.
- (c) The head fixture's census after the rebuild, recounted by `test_capture_tag_activation.py`: 0 certified,
  71 frozen incomplete, 6 inventory rows, unchanged.

**Fixture.** Main's tracked 279 file, a backup-API copy outside the checkout, `apply_migrations` under
`upgrade_allowance(UPGRADE_SCRATCH_COPY)` applied `[280]` only; `wal_checkpoint(TRUNCATE)` (0, 0, 0),
`journal_mode=DELETE` (header bytes 1/1), `integrity_check` ok, `foreign_key_check` empty, written back with
`backup_database`, no companion files; head 280; fifteen objects added, none removed, `text_write_provenance` alone
redefined; 8,097,792 bytes. The README section names head 280.

**Pins and goldens.** The nine identity pins that read the default tag moved (`A1-A4.manifest_hash.init`,
`C3.boundary.init`, `C3.boundary_offer.init`, `C3b.chooser`, `C3b.chooser_offer`, `C3b.start_key`,
`C3b.start_key_offer`, `C5.init`, `C6.init`); with the chain's last tag set back to mvp-0.81 each equals main's value,
so the tag string is the only reason, and they were written with `--write`. This step's three pins were added from
the branch. Goldens regenerated by their writers: the diagnosis journey (equal to the branch's but for the tag
string), grade application and placement stored misses (the tag, and the capture ids and request hashes that hash
it); the CLI surface's and the effective defaults' default tag is mvp-0.82.

**Verification** (memory-capped scopes through the `env -i` wrapper; no model or network call).
`scripts/affected_tests.py --base origin/main` names the whole suite (`tests/helpers.py`): all 1,717 test files in 18
chunks of 100 at -n 4 behind the full-suite lock, on the merged source: **36,393 passed, 0 failed, 134 skipped,
43 xfailed**, which includes `test_migrations.py`, `test_upgrades.py`, `test_tracked_fixture_databases.py`,
`test_public_tip_guards.py`, the hold censuses and the structure ratchets. `scripts/check_gate_partition.py`: 36,570
collected, landing 36,504 + arc close 66. `ruff check` clean; `lint-imports --no-cache` 55 kept, 0 broken. Structure
numbers at or under the goldens: largest component 86, modules in a cycle 221, root modules 37, private patch sites
467, `attempts.py` 5,961 lines, golden JSON lines 322,396. Vault references regenerated after the last source
commit; a second run changed nothing; the four validators pass. Not run: owner-lane copies.

## Fourth review fix round (2026-12-04, Opus)

The third scoped review of `7be0c4a681` (land after fixes, no blocker) found four defects, fixed with the least
machinery (ledger D8-45 to D8-48):

- **N1, usage of a restored run.** The practice door and the regrade finish a restored grade's run with no client
  (`meter`), on success and failure, as the teach-back finish already did, so the tokens recorded when the call was
  paid for stand. Fail-first: with the client passed, the retry wrote (0, 0) over (100, 10).
- **N2, the output cap in the request identity.** `ai.transport.generation_settings` now carries the provider
  profile's `max_tokens` and, given a configured allowance, the output limit and ceiling `generation_limit` would
  apply (the arithmetic is one function, `execution.limits_under`, which `generation_limit` itself uses). The CLI
  states its metered grading allowance with its admission (`grading_admission(..., allowance=...)`, from
  `ReviewSpend.generation_allowance`, which `request` uses for its own limit); remaining-spend counters stay outside
  and nothing is admitted for the lookup. Fail-first: with the cap left out, a changed cap restored the old grade
  (one paid call). The `D8-paid-result` pin moved (`--write`); no other pin moved.
- **N3, one restored regrade published once.** Inside the regrade's publication transaction, before anything is
  written: the attempt must still be at the grading epoch its operation names (`paid_grades.require_epoch`) and its
  exact paid row must move from validated to published (`paid_results.claim`, a compare-and-swap); either failing
  raises `AlreadyPublished`, the transaction rolls back, and the call answers with the grade already published.
  Fail-first: without the claim, two retries that restored one row gave three grading revisions, three blind
  records and two queued diagnoses where one regrade gives two, two and one. The practice, teach-back and lesson
  doors keep their own uniqueness (a submission's or an attempt's id) and their operation-wide mark.
- **N4, lesson timing.** `tests/test_lesson_paid_grade_recovery.py` drives a lesson check and a lesson probe through
  the lesson doors: the recording fails after the paid grade was kept, the retry 30 minutes later records it with
  no second paid call, and the attempt and its evidence carry the retry's instant. Both fail at `f51dfe34ad` (the
  evidence was dated at the first try).

The grade-application golden moved by its writer (the regrade's paid-result key carries the request hash).

Then origin/main `053f54d28f` was merged (the calibration import rebuild, three offline experiment harnesses; no tag,
no migration): conflicts only in the ledger and generated notes; the chain's tail stays mvp-0.80, mvp-0.81, mvp-0.82
and the migration head 280. Verification on the merged source (memory-capped, `env -i` wrapper, no model call):
`scripts/affected_tests.py --base origin/main` names the whole suite; all 1,722 test files in 18 chunks at -n 4:
**36,488 passed, 0 failed, 134 skipped, 43 xfailed**; `scripts/check_gate_partition.py` 36,665 collected (landing
36,599 + arc close 66); `ruff check` clean; `lint-imports --no-cache` 55 kept, 0 broken; structure numbers unchanged
(largest component 86, cycles 221, root modules 37, private patch sites 467, `attempts.py` 5,965 lines, golden JSON
lines 322,396); identity pins: only `D8-paid-result.{plain,stuck}` moved. Vault references regenerated after the
last source commit; a second run changed nothing; the four validators pass. Not run: owner-lane copies.
