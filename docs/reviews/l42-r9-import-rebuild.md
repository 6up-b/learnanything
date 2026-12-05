# Calibration imports rebuild and report their effect

Owner decision, Dec 3 2026: **rebuild at import and report it**. Implemented on
`fix/l42-r9-import-rebuild`, based on `ffe95eac68b5a6ec90ad720709fa6c9285f25dde`.
The changes are uncommitted. Runtime validation is pending: this checkout has
no `.venv`, despite the task's environment description.

## Read these decisions first

- No algorithm tag, migration, new replayer, or kill switch. Under
  `docs/algorithm-change-playbook.md` step 1, the meaning of a calibration and
  replay's latest-matching-model rule are unchanged. The operation now publishes
  the state an explicit rebuild already computes, at import time. Neither the
  resolver, interpretation arithmetic, replay nor fit implementation was edited.
- Use the whole existing `rebuild_all_derived_state` orchestrator. Its ordered
  owners include mastery, canonical projections, scheduling and the lesson fit.
  Restricting this to a new mastery/fit path would miss dependent state. Cost is
  a whole-history rebuild for a bundle containing new models; duplicates skip it.
- A single `Repository.atomic()` encloses every model/alpha insert, replay, report
  calculation and the rebuild receipt. It takes the existing immediate writer
  lock; nested stores and the orchestrator borrow that connection. Any exception
  rolls the entire import back, including earlier models in a multi-model bundle.
  No checkpoint runs inside the transaction. This fixes the additional partial
  bundle defect recorded as L42-R9a.
- Replay runs in a nested savepoint. If its semantic snapshots agree, rolling back
  that savepoint discards the trial rebuild, including its receipt, timestamps and
  reminted rows, while the outer transaction retains the imported models. A
  duplicate bundle skips replay and writes no rows. This is a rollback of trial
  computation, not a second replayer or an alternative derivation.

## Door census

Searched `src`, `scripts` and `tests` for the import function, repository insertion
method and SQL references to `grader_calibration_models`.

| Door or writer | Treatment |
|---|---|
| CLI `calibration import-bundle`, YAML or JSON | Calls the atomic ops service, with its loaded vault and repository. Existing positional argument/options unchanged. |
| Python `attempts.grader_calibration.import_calibration_bundle` | Moved to `ops.calibration.import_calibration_bundle(vault, repository, bundle, *, clock=None)`, now returning the report. Its sole production caller was the CLI. No public insert-only import remains; `_insert_bundle` is private to the operation. |
| Sidecar | No model import/replacement door exists. `handlers/calibration.py` starts, reads and stops practice calibration sessions; it does not import grader models. No new endpoint added. |
| Other ops/scripts | No existing model import/replacement entry point found. The new ops service is the application boundary for future callers. |
| `Repository.insert_calibration_model` | Content-addressed persistence primitive, used inside the transaction. Not an application import door. |
| `grader_calibration.seed_heuristic_priors` (two insertion sites) | Internal heuristic initialization, including the existing fitted-prior reseeding design. Not bundle import or explicit replacement; unchanged. |
| `grade_resolution._persist_fallback_model` | Internal materialization of a fallback for an interpretation FK; unchanged. |
| `probe_robust._persist_pinned_channel` | Immutable decision-time snapshot of the pooled channel, not an import; unchanged. |

The bundle model identity, content hash, status, alpha and provenance construction
was moved intact from the old function. The database has no new model UPDATE or
DELETE path. Parameter fitting/heuristic reseeding is outside this import fix.

## Report and no-op boundary

JSON preserves `version: 1` and `imported_model_ids` and adds `message` and
`rebuild`. No incompatible CLI parameter change: `tests/cli_surface.json` stays
unchanged.

`rebuild` contains `replayed_attempts`, `rebuilt`, `changed` and `families`. Each
family reports before/after row counts, added/removed/changed/unchanged counts and
its largest absolute numeric movement, including the row key, field, before,
after and signed delta. Nested fit JSON numbers are included; a family without
comparable changed numbers has `largest_movement: null`.

The existing shadow snapshot/diff machinery is exposed for reuse. Its default
mastery/facet/schedule report keeps its existing shape; the import opts into the
lesson weight, lesson trace and confidence calibration families, plus answer
details, surprise and adaptive difficulty state/traces (families `adaptive_difficulty` and `adaptive_difficulty_trace`). Keeping answer details
in the comparison prevents a capped mastery estimate from hiding a changed
applied-noise record. Semantic comparison excludes the specs' write timestamps
and surrogate identifiers. The default `_learner_state_snapshot` name remains
available to existing readers.

Plain output uses the returned message:

> Importing this calibration re-read N past answers; M estimates moved.

Here N is the orchestrator's replayed-attempt count, not a claim that N grades
changed or that only matching answers were visited. M counts mastery rows added,
removed or changed. A no-change result adds “No estimates changed.” The JSON
counts fit changes separately. `rebuilt` means the replay's writes were retained;
a new nonmatching bundle can report answers re-read while `rebuilt` is false.

## Tests added and evidence still owed

`tests/test_calibration_import_rebuild.py` uses `tests.helpers.create_basic_vault`
and the existing teacher fixtures (which build on the shared vault helpers).
Model-grade fixtures enter through `apply_attempt`; teacher calls use the local
scripted fake. No network, live model or paid call is needed.

- CLI and ops imports: mastery moves, numbers and largest mastery movement match
  stored rows, and another orchestrated rebuild leaves the same semantic snapshot.
- CLI and ops late replay failure: inject failure at the lesson-weight runner,
  after checking that mastery already moved in the transaction; all stored rows
  must equal the pre-import snapshot, including calibration and receipt rows.
- CLI and ops nonmatching new bundle: only calibration model/alpha tables may
  change. Reimporting that bundle must change no table and report zero replayed
  answers. Both report no estimate movement.
- Plain CLI: prints the learner message with the counts.
- Multi-model validation failure: an invalid final model rolls back prior inserts.
- Lesson history through the CLI: mastery moves and the lesson weight's fit and trace stay where they were (the
  fit reads the curve each grade was applied with, since `mvp-0.72`); the report says so family by family and its
  counts match stored rows; a second rebuild holds.

No existing test assertion was edited or weakened. The orchestrator ran the new file and the neighbouring
rebuild, grade-resolution, lesson-weight, identity-pin, structure, architecture and CLI-snapshot files (528 passed),
`ruff check` and `lint-imports` (55 kept). Two corrections were made after that first run: the import service read a
private name across a package boundary (`model_content_hash` is now public), and the lesson test had expected the fit
to move, which it does not. With the rebuild call removed, eight of the nine new tests fail.

The limited unchanged-behaviour claim has static evidence only: the resolver,
replayers, fit and algorithm constants have no diff; bundle hash/row construction
was moved intact; default shadow specs and their ordering remain the same.
Runtime evidence, including identity pins, is still owed. Import timing, atomicity
and output intentionally change.

## Commands and results

All attempted Python commands used the prescribed isolated environment prefix.
The first targeted pytest attempt was:

```sh
python -m pytest -q -n 1 -p no:cacheprovider tests/test_calibration_import_rebuild.py
```

Result: `/usr/bin/python: No module named pytest`, exit 1. Inspection confirmed
`.venv` and its binaries do not exist. The prefix therefore selected system
Python; two earlier edit-only Python scripts also fell through to it (exit 0).
This unintentionally missed the venv-only requirement. No further Python command
was run after discovering it, no dependency installation was attempted, and no
other checkout was read. No run was killed.

`git diff --check`: exit 0, no output. Writer/caller census and schema checks were
read-only local `rg`/`sed` inspection. `git status --short` lists only the files
in this change. No commit was attempted; tip remains the base listed above.

## Orchestrator verification

Prepare the promised checkout `.venv`, then run each command separately under
this prefix (including all Python, pytest and lint commands):

```sh
mkdir -p .codex-scratch/{home,codex,cfg,tmp}
env -i PATH="$PWD/.venv/bin:$PATH" HOME="$PWD/.codex-scratch/home" \
  CODEX_HOME="$PWD/.codex-scratch/codex" LEARNLOOP_CONFIG_DIR="$PWD/.codex-scratch/cfg" \
  LANG=C.UTF-8 TMPDIR="$PWD/.codex-scratch/tmp" <command>
```

Commands, one at a time:

```sh
python -m pytest -q -n 1 -p no:cacheprovider tests/test_calibration_import_rebuild.py
python -m pytest -q -n 1 -p no:cacheprovider tests/test_shadow_rebuild.py tests/test_grade_resolution_pipeline.py tests/test_grader_channel_prior_knobs.py
python -m pytest -q -n 1 -p no:cacheprovider tests/test_lesson_weight_facts.py tests/test_lesson_weight_facts_integration.py tests/test_rebuild_equivalence.py
python -m pytest -q -n 1 -p no:cacheprovider tests/test_identity_pins.py
ruff check --no-cache src/learnloop/attempts/grader_calibration.py src/learnloop/cli/calibration.py src/learnloop/ops/calibration.py src/learnloop/substrate/shadow_rebuild.py tests/test_calibration_import_rebuild.py
lint-imports --no-cache
```

Repeat identity pins after each eventual source commit; stop if a pin moves.
After validation and source commits the orchestrator, not this worker, regenerates
and validates references:

```sh
python docs/learnloop-architecture-vault/_scripts/generate_all.py
python docs/learnloop-architecture-vault/_scripts/db_validate_reference.py
python docs/learnloop-architecture-vault/_scripts/module_validate.py
python docs/learnloop-architecture-vault/_scripts/validate_vault.py
```

Not verified: pytest (including mutation sensitivity), ruff, import contracts,
identity pins, large-vault runtime/cost, owner-copy history or GUI output. No
owner vault was opened. No socket/browser/bubblewrap tests were attempted; those
are not runnable here. References and `CLAUDE.md` were not edited. Scratch files
are removed before handoff. The orchestrator commits; use the required
`Co-Authored-By: Codex <noreply@openai.com>` trailer.
