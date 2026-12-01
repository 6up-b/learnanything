# Notebook authoring H5: the sandboxed runtime for authoring

- **Base:** `a45c878b27` (origin/main); branch `notebook/h5-authoring-runtime`. Date 2026-12-01.
- **Scope:** track H's H5 (`spec_notebook_activities_v1.md` §11.2 items 3 and 4, §11.10's "verification reads
  artifacts only" and "missing cells fail the run"; the H2–H4 record's hand-off: "run the named revision and the
  example slice in the real sandbox … bind receipts to the revision"). The spec has no H5 row of its own (ledger
  NBH-2); this record says how it was read.
- **No model call, no vault, no owner notebook.** The notebooks run are the tracked synthetic ones in
  `tests/notebook_runtime_helpers.py`, small project-authored ones in the tests, and one installed wigglystuff
  example.

## Read first: what was built and the judgment calls

`learnloop notebook check PATH --scope run --out DIR` runs a marimo notebook in the notebook runtime's sandbox and
writes `run.json` and `run.txt`. It reports, per cell and per state: whether the cell ran, how often, whether it
finished, its errors (type, exception type, message; never the traceback), its last output's kind (mimetype and
channel), size and a digest, its stdout and stderr sizes, and its time by the kernel's own clock; per state, the
outcome, wall time, the session's restarts, start time and memory, and marimo's own notices ("Kernel stopped: …").
Exit 0 means the run checks passed, 1 findings, 2 a refusal (no sandbox here, a bad path, an output that exists;
an output is refused before the sandbox starts). Every report says `review_status: incomplete`, `accepted: false`.

Judgment calls, for the diff reader:

1. **Where the code sits.** The pure part (message reduction, receipts, checks) is
   `notebook_authoring/run_record.py` and `run_check.py`. The part that starts servers is
   `src/learnloop/cli/notebook_headless.py`, beside the CLI adapter, and the run check takes it as a `run` callable.
   Two existing tests decide this, and neither was loosened: the harness imports nothing of LearnLoop outside itself
   (`test_harness_has_no_learnloop_dependencies_outside_itself`), and the runtime package opens no connection but to
   a session's Unix socket and touches no host path outside `hostfiles` (`test_the_runtimes_http_only_ever_targets_
   its_sessions_unix_socket`, `test_no_unsandboxed_call_site_touches_a_host_path_without_the_safe_helpers`). The
   headless runner is a frame's client over TCP to the session's `127.0.0.1` proxy, which the runtime package must
   not be, so it went next to the one module that may join the two. The first draft put it in the runtime; those
   two tests failed it, and it moved. The new CLI module joins the import contract that keeps production code from
   the harness (`pyproject.toml`), since every CLI module but `notebook.py` must be listed there.
2. **The path a learner's notebook takes.** The runner opens a runtime session (the hardened sandbox, the scope's
   memory, CPU and task caps, the proxy, the supervisor), joins it as a frame (WebSocket, then `instantiate`), and
   releases held cells through `NotebookRuntime.release`, the sidecar's path. Nothing runs the notebook as a script
   or `app.run()` (§11.2: Hint and WidgetFlow raise there). The caps are the notebooks settings' defaults
   (2048 MiB, 256 MiB scratch); no vault is read.
3. **The states.** `locked` twice, each in a fresh session (same-seed reproducibility, §11.2 item 3), and after
   the first, `released`: every held cell released at once, so an error behind a gate is seen (the prototype's
   brace crash sat behind one). Per-gate states (correct, each mutant, junk, free text through the synthetic-commit
   interface, H4's manifest states) need NA2's SDK and host commit path, which do not exist yet: a notebook calling
   `ll.commit` today fails at `ll`, and the record says so as a cell error. That part of the hand-off is left to
   NA2 (below).
4. **When a state is over.** A state settles when marimo has sent `completed-run`, no cell is queued or running,
   and the socket stays quiet for 0.5 s (a release is two kernel requests; the second run follows the first's end
   within milliseconds). Otherwise it ends `timed_out` at 120 s, or `crashed` when the server closes the
   connection (the server died, or the kernel exited: marimo then sends "Kernel stopped" and closes). Both values
   are registered `keep` constants in the runner (machine safety and a guardrail, not parameters).
5. **Crash recovery's defined outcome.** A crashed or timed-out state is recorded as such, its cells unfinished or
   not run, and its session is closed (graceful, then forced); the supervisor's automatic restart is not waited
   for. `runtime.close()` runs last whatever happened. The sandbox tests show no server process group outlives a
   run in either case.
6. **Reproducibility without false alarms.** marimo writes a per-render `random-id` into every UI element's HTML
   and a fresh model id into every anywidget's; both are taken out before an output is digested (the model ids by
   their order of creation). Any other tool that writes per-run identifiers gets a `volatile` regular expression in
   its one `TOOL_NOTES` entry; none needed one here, so none was added.
7. **What a "due" cell is.** From the parser's dataflow graph (H1), not marimo's messages: locked, every cell but
   the held ones and their descendants; released, the released cells and their descendants.
8. **The record holds no output text.** Digests and sizes only, so a run report can be kept beside a revision
   without copying what a notebook showed (error messages are kept, cut at 500 characters).

## The checks

Each is a pure function over a record in `run_record.RUN_CHECKS`, and `tests/test_notebook_run.py`'s
`SELF_TEST_BREAKS` holds one deliberate break per check; a check without a break fails the build
(`test_every_check_has_a_deliberate_break`). None limits what an author may build: no output size, run time or
widget is refused.

| Check | Finding | Self-test break |
|---|---|---|
| `outcomes` | `run_incomplete`: a state timed out, crashed, failed to start or was refused | a locked state ended `timed_out` |
| `errors` | `cell_error`: a cell's last run raised, held cells included (`mo.stop` is not an error) | a released held cell raised `KeyError` |
| `due_cells_ran` | `cell_not_run`: a cell due in a state never ran there | a due cell never ran |
| `cells_finished` | `cell_unfinished`: a cell started and never finished | a cell left `running` |
| `coverage` | `coverage_gap`: fewer than two locked passes; held cells but no state that released all of them; marimo reported other cells than the parser reads | one locked pass |
| `reproducible` | `not_reproducible`: a cell's output differs between locked passes | a changed output digest |
| `bound` | `stale_run`: the record is of other bytes, other pins or another schema | other artifact bytes |

## Example slices

`run_check.execute_example(row, run=…)` turns an H3 candidate slice (its focal cell and ancestors) into a notebook
of its own with the cell writer and runs it like any revision: `execution` becomes `passed` only with no finding,
with a receipt naming the slice's bytes, the pins and the findings; `render` stays `pending` for the layout run.
The test runs one installed wigglystuff example (Slider2D's) to `passed`. The catalog export still writes
`execution: pending`: running all 179 candidates (about 4 s each) is a command for the owner-side path, not wired
into the export here (open, below).

## Measurements (this machine, the synthetic notebooks)

| Measure | Value |
|---|---|
| Server start to ready (per session) | 0.49 s |
| Locked state, instantiate to settled (including the 0.5 s quiet) | 0.78 s |
| Released state (one held cell, its two runs) | 0.51 s |
| A whole run of the synthetic or lesson notebook through the CLI (three states, two sessions) | about 4.4 s |
| Session memory at the end of a locked state | 119 MB |
| A cell past a 4 s budget, both passes | 10 s, `timed_out`, process groups gone |
| A server killed by its own cell, both passes | about 1 s each, `crashed` |

## Evidence

- **Fail first.** The first end-to-end run of the synthetic notebook reported `coverage_gap` and `cell_not_run`
  for the released state: marimo names the cells once per session (at the frame's join), so the released state's
  own messages carry no `kernel-ready`, and its receipts matched no cell. The coverage check caught the harness's
  own bug before any test was written; the record now reads a released state's cells from its session's locked
  state (ledger NBH-12).
- **Sandbox tests** (`tests/test_notebook_run_sandbox.py`, marker `notebook_sandbox`): both tracked sample
  notebooks end to end through the CLI with no finding, held cells run only once released; the brace crash in a
  held cell found only in the released state; a cell past its budget; a server killed mid-run and a kernel that
  exits (`crashed`, marimo's "exited with error code 3" kept); an unseeded draw (`not_reproducible`) and a seeded
  one (clean); the installed Slider2D example slice executes.
- **Pure tests** (`tests/test_notebook_run.py`): the clean record passes, each break fails its check, marimo's
  per-run identifiers and a tool's `volatile` pattern, errors without tracebacks, `mo.stop`, a second run replacing
  the first's error, coverage cases, stale pins, the report files and a refused output (the runner not called),
  `marimo_message_problems()` empty on the pinned marimo, and the runtime adapter's `is_completed_run`.
- **Interfaces.** The marimo messages read are named in one place each: `run_record` (`kernel-ready` with its
  `configs`, `cell-op`, `completed-run`, `model-lifecycle`, `banner`, the error mimetype and `ancestor-stopped`,
  checked by `marimo_message_problems`) and the runtime adapter (`completed-run`, checked by `interface_problems`).

## Found on the way

- **NBH-11 (open):** a released held cell runs twice. `NotebookRuntime.release` enables the cell (marimo runs it
  when it went stale while held) and then runs it explicitly; every released cell in these runs reports
  `runs: 2`. The learner sees the second run's output; a reveal with an unseeded draw or a side effect does it
  twice. Not learner-visible harm today (no lesson notebook is authored yet); the fix belongs with NA2's commit
  path: send the explicit run only for released cells marimo did not run after the config change.

## Not done here, and what it needs

- **Submissions through the host** (correct, each declared mutant, junk, free text) and receipts per gate state:
  NA2's SDK, sidecar key protocol and synthetic-commit interface. The record's states and checks take more states
  without change (a state is a label, a pass and its messages).
- **Render** (screenshots, layout): H6, which needs a browser on the frame URL this runner already has.
- **The catalog's full execution pass** (`execution` filled for every slice in an export) and the H8 manifest's
  `execution_receipts` filled from a run report: H8.
- **The packaged app** is untouched; the runner is the owner-side path only.

## H6 was not started: what it needs

H6 (layer 1 of §11.5: per-cell overlap, clipped or cut-off text and display math, narrow or off-center outputs,
the palette) measures the rendered DOM, so it needs a browser on each state's page. The pieces it can stand on
exist: the headless runner holds each session's frame URL in every state, and the run record names the cells and
states a layout record would be keyed by. What it still needs:

1. **A browser the gate can run.** Playwright is not a project dependency: the desk harness and the NA0.2 gate
   run it as `uv run --no-sync --with playwright==1.65.2`. Either the `notebook` extra gains Playwright (the lock,
   `LICENSES.txt`, the parser-pin style admission check) so H6's browser tests run in the landing gate, or H6 keeps
   its checks pure (over recorded measurements, with self-test breaks, in the gate) and its browser drive
   owner-run beside the desk harness. The owner's or orchestrator's call.
2. **The measurement itself**, done in the page per §11.5's lessons: each cell scrolled into view before it is
   measured (marimo renders lazily inside its own scroll container), text compared per line fragment
   (`getClientRects`), `scrollWidth > clientWidth` on clipped boxes, SVG text against its `viewBox`, and KaTeX
   display math (`.katex-display`) against its box for the owner's LaTeX sizing rule. The app view's cell
   container attribute must be confirmed on the pinned marimo before anything keys on it.
3. **Two presentation values** the spec registers as `keep` settings (what counts as "much narrower than the
   cell" and "off-center", in pixels against the cell): owner-set, not invented here.
4. **Registered widget exceptions** (§11.5: text inside a collapsed `<details>`, FormulaAnimation's off-stage
   steps), one declarative entry each, as the tool notes are.

## Verification

Commands ran in the worktree's venv (`uv sync --extra dev --extra mobile --extra tui --extra notebook`), pytest
in a 5 GiB scope at `-n 4`, other Python through an `env -i` wrapper (empty HOME, CODEX_HOME,
LEARNLOOP_CONFIG_DIR). Runs that start the sandbox outside pytest also passed `DBUS_SESSION_BUS_ADDRESS` and
`XDG_RUNTIME_DIR`, without which `systemd-run --user` cannot reach the user manager and the runtime refuses.
The gate's results are in the section below.

### Gate

| Command | Result |
|---|---|
| The mandatory files (identity pins, retired config identities, architecture, test layout, effective defaults golden, CLI help snapshot, structure ratchets, every `test_notebook_*` file, `test_plan_first_transport.py`), `-n 4` | 787 passed, 1 failed: `test_http_clients_are_imported_only_by_audited_modules` named the new headless module; it joins that audit list with its reason (the session's `127.0.0.1` proxy only); rerun 56 passed |
| `scripts/affected_tests.py` on the source and test diff (199 files; `pyproject.toml` alone selects the full suite, so it was left out of the selection: its one change adds the new CLI module to an import contract, checked by `lint-imports` and `test_notebook_isolation.py`), two chunks at `-n 4` behind the shared lock | 2516 passed, 3 skipped, 1 xfailed; 2946 passed, 10 skipped, 2 xfailed |
| `ruff check` | All checks passed |
| `lint-imports --no-cache` | 55 kept, 0 broken |
| `scripts/check_gate_partition.py` | landing 35351 + arc_close 66 |
| The four vault validators, after the regeneration | all four exit 0; a second `generate_all.py` run changes nothing |

**Existing assertions changed:** none. One audit list gained an entry (`HTTP_MODULES` in
`tests/test_plan_first_transport.py`) and one import contract a source module, both designed to grow.
