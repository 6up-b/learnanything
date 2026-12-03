# D8 provenance implementation work — incomplete

2026-12-03. Part 1 was developed from `bbecc8da7b36e86e635a01c3ac596d70f1bff151`; the orchestrator committed it
at `4ab79cae2bccd59aab38f8c2ce0bab2bba374844`, the unchanged tip for the part 2 continuation below.
The worker made no commits; the orchestrator owns staging and commits. This is **not a completed D8 landing**.
The six owner defaults are accepted. None was reopened or replaced by a switch.

Number reservation on this checkout: successor `mvp-0.80`; capture migration **279**.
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
