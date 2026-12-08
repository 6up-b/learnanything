---
title: ADR-019 The oldest supported tag
aliases:
  - Oldest supported tag
  - The floor
  - OLDEST_SUPPORTED
status: active
doc_version: 1.2.0
implementation_version: mvp-0.87
decision_date: 2026-11-12
decision_status: accepted
amends: ADR-012 Freeze the compatibility substrate
last_reviewed: 2026-12-07
source_commit: 86f29b0d390ed2ecdbb0347d98ccb1175ac52728
source_commit_timestamp: "2026-11-23T23:12:28-05:00"
source_paths:
  - src/learnloop/algorithm_versions.py
  - src/learnloop/version_floor.py
  - src/learnloop/vault/loader.py
  - src/learnloop/activation_journal.py
  - src/learnloop/ops/doctor.py
  - src/learnloop/remote/runtime.py
  - src/learnloop_mobile/host.py
  - src/learnloop_sidecar/handlers/app.py
  - src/learnloop/substrate/shadow_rebuild.py
  - src/learnloop/cli/app.py
  - src/learnloop/ops/upgrades.py
  - tests/test_version_floor.py
  - tests/test_upgrades.py
  - tests/helpers.py
  - docs/reviews/refactor-d1.md
  - docs/reviews/refactor-d3.md
  - docs/reviews/refactor-floor-2-design.md
  - tests/below_floor_upgrades.py
tags:
  - learnloop/decision
  - learnloop/algorithm
  - learnloop/compatibility
---

# ADR-019 The oldest supported tag

## Context

Every algorithm successor since `mvp-0.9` kept its predecessor's code reachable: an upgrade module per link (`learnloop upgrade` walks the chain), a tag gate wherever behaviour changed, and a kill switch that serves the predecessor exactly. Any vault, at any tag, could be opened and served. The owner's vaults are all far past most of those tags (Nov 12: the live ones at `mvp-0.54` to `mvp-0.57`, the retired ones at `mvp-0.6` and `mvp-0.8`), so most of that code serves no vault, while the test suite mostly checks it (refactor strategy v3, finding 3).

## Decision

One constant, `algorithm_versions.OLDEST_SUPPORTED`, names the oldest tag a vault is opened at (the floor). It was `mvp-0.58`, the chain's head when it landed; the owner upgraded all three live vaults to it on 2026-11-12. Since the second floor (below) it is `mvp-0.84`. Moving it is that one line, one hop in the route and the table's rows at or below it.

- **A vault below the floor is refused at open** with `learnloop.version_floor.BelowOldestSupported`, which names the vault's tag, the floor and the commands that bring the vault there. Every door checks: `load_vault` (every CLI command, the desktop sidecar, the TUI, scripts, and the MCP server's and phone host's per-request loads), `learnloop doctor` before `--fix-state` writes anything, the MCP server's and phone host's attach (as their own `SchemaMismatch`, exit 78, so a supervisor does not restart them in a loop), and the desktop's `initialize` (error code `vault_below_oldest_supported`).
- **A vault whose `learnloop.toml` names no `algorithm_version` is refused the same way.** `learnloop init` always writes the key and the upgrade only rewrites it in place, so only a vault from before the key lacks it; the field's default exists for configs built in code and never stands for a vault's tag.
- **A journal of an unfinished upgrade from below the floor is refused the same way**: completing it runs that link's upgrade code, which is old-vault code.
- **A shadow rebuild cannot be forced below the floor** (`--set algorithms.algorithm_version=...` below it is refused).
- **A tag this code does not know is refused the same way** (refactor D6, ledger D-31): a vault, or a journal, naming a tag outside `SUCCESSOR_CHAIN` that is not below the floor (a newer checkout's, or another shape) raises `version_floor.UnknownAlgorithmVersion`, a `BelowOldestSupported` with no upgrade route whose message says a newer LearnLoop wrote the vault, at every door above (the desktop's error code stays `vault_below_oldest_supported`; its message says the rest). A shadow rebuild cannot be forced to such a tag either.
- **Nothing on this code opens a vault below the floor, `learnloop upgrade` included** (amended by refactor D3: the upgrade chain has left the code). The refusal names the route through the code of each floor's git tag (`version_floor.FLOOR_ROUTE`, oldest first; below): for a vault at `mvp-0.58` or later, `git worktree add ../learnloop-pre-floor-mvp-0.84 pre-floor-mvp-0.84`, then `uv run --directory ../learnloop-pre-floor-mvp-0.84 learnloop upgrade --vault <path>`; for an older one, first `git worktree add ../learnloop-pre-floor pre-floor` and `uv run --directory ../learnloop-pre-floor learnloop upgrade --vault <path>` (preceded by its `--to mvp-0.7`, `--to mvp-0.8` and `--to mvp-0.9` for a vault older than the chain); then open the vault here. `version_floor.upgrade_commands` is the one place that names the route.

## The upgrade table (refactor D3)

The upgrade from the floor up is one table, `learnloop.ops.upgrades.UPGRADES`: a row `Link(tag, activate)` per successor, its predecessor the tag before it in `SUCCESSOR_CHAIN` (the first row's is the floor), `activate` one of `idempotent_projection`, `whole_vault_rebuild` or an `Activation` of its own. Every row activates the same way: one transaction under the vault mutation lock, the journal written before the config's publication, the publication last, completion read from the activation's own receipt; the CLI and the desktop sidecar install the table's completion for an interrupted activation. `learnloop upgrade` walks the rows from the vault's tag. It replaced 47 upgrade modules (one per link from `mvp-0.7`, each a copy of the same journal, transaction and publication) and the CLI's 48-branch dispatch. A new tag is one constant, one row and one test row; `tests/test_upgrades.py` runs every kept property over every row on one small vault.

When the floor rises, the rows at or below it go with the gates and kill switches (the rule below), so the table always starts at the floor.

## Restoring a backup below the floor

A vault below the floor is upgraded by the code that still has the links it needs, one annotated git tag per floor: `pre-floor`, the last commit before the chain left (it upgrades any vault to `mvp-0.59`), and `pre-floor-mvp-0.84`, the last commit whose table ran from `mvp-0.58` (it upgrades a vault at `mvp-0.58` or later to its own head, past the second floor).

1. Restore the backup to its own folder (never over a live vault).
2. For a vault below `mvp-0.58`: check out `pre-floor` in a separate worktree (`git worktree add ../learnloop-pre-floor pre-floor`), `uv sync` there, and run `uv run learnloop upgrade --vault <restored vault>` from it (with the `--to` steps the refusal names for a vault older than `mvp-0.9`).
3. Then, for every vault below the floor: the same with `pre-floor-mvp-0.84` (`git worktree add ../learnloop-pre-floor-mvp-0.84 pre-floor-mvp-0.84`, `uv run --directory ../learnloop-pre-floor-mvp-0.84 learnloop upgrade --vault <restored vault>`).
4. Open the upgraded vault with the current code. It is at `pre-floor-mvp-0.84`'s latest tag, at or past the floor; `learnloop doctor` and `learnloop rebuild --shadow --json` check it, and `learnloop upgrade` takes it on from there if the current code has later rows.

The refusal at every door prints these commands for the vault's own path (`version_floor.upgrade_commands`). A clone fetched without tags cannot follow the route; `git fetch --tags` brings them.

**What a route tag can and cannot do.** At either tag only `learnloop upgrade` opens a vault below that tag's own floor. At `pre-floor` only `learnloop upgrade` opens a vault below the floor (its `version_floor.upgrading` allowance); every other command there refuses it, as here. So a link whose upgrade refuses until another command has run cannot be completed by running that command. Read from the tagged code, one link does that: `mvp-0.12`'s same-cause guard. With `recurrence.require_guard = true` and the guard not passed for the configured judge, that upgrade refuses and asks for `learnloop recurrence guard` (`--from-run` for the citation path), which is refused below the floor at `pre-floor` and on this code. The only route is the tag's documented switch: set `recurrence.require_guard = false` under `[recurrence]` (the default since 2026-10-12), and the upgrade reports the guard's status as notes and proceeds. A vault that must keep the guard required cannot be upgraded through `pre-floor`; the guard's verdicts can be recorded once it is at the floor. The refusal names this for a vault below `mvp-0.12` whose config requires the guard. No other link's refusal asks for a command: `mvp-0.7`'s readiness problems are vault files to edit (unregistered evidence facets, incomplete facet contracts), and the same-cause judge's model is a config setting (`ai.routing.same_cause_judge`), consulted only while the guard is required.

## The floor follows the vaults

A standing rule (owner-approved, refactor strategy v3 §2.18 L7): when the owner's `scripts/vault_report.py` shows every live vault at or past a tag, one chore step raises `OLDEST_SUPPORTED` to it and removes the gates and kill switches at or below it. A successor gates its own new semantics. Some have a kill switch, including switches kept for simulation. Others, including the grade-channel fix and D8 capture tags, use the tag alone.

A removed switch's field goes into `config/retired.py`'s `RETIRED_FIELDS`, so a vault whose `learnloop.toml` still sets it loads (the key is read by nothing) and every identity that dumped its section keeps its bytes. The kept-because list (`tests/test_kill_switches.py`'s `KEPT_BECAUSE_AT_OR_BELOW_THE_FLOOR`) names each tagged switch at or below the floor that is still in the schema, with the reason it stays; a switch at or below the floor that is in the schema and not on the list fails the test, and a removal deletes the field, its row in `config/kill_switches.py` and its line on the list together. Refactor D7's first batch began the removals at the floor `mvp-0.58` (`docs/reviews/refactor-d7a.md`): the list went from 94 switches to 87, to 85 with its second part, to 84 with its third (`eligibility.enabled`), and to 82 with its fourth (`diagnosis.split_enabled` and `diagnosis.shadow`: every vault grades new answers blind; jointly graded history is read by its missing blind record, and tests that need it build it with `tests/joint_grading_helpers.py`). D7's third batch (Today: the plan, the router frame, reading paths, intent, capture; `docs/reviews/refactor-d7e.md`) took it to 75 with its first part: `adaptive_difficulty.generation_contract`, `router.probe_tie_admission`, `intent.enabled`, `intent.recall_targets_enabled`, `followups.enabled`, `reading_paths.plan_uses_path` and `curriculum.plan_uses_path`; and to 71 with its second: `router.lesson_suggestions.enabled` and `.in_objective`, `teacher.probes` and `data_capture.serving` (the one replay-read switch of the batch: every vault's router outcomes are derived as `router_outcomes_v3`, as they were with it on). The section that refuses unknown keys (`[router.lesson_suggestions]`) still refuses them; its retired keys are taken out before validation, so a vault that sets them loads. Where a switch's off branch was also a kept feature switch's (the Guide's paths, the curriculum, AD's master switch), that switch now reaches it, and a test of that branch goes through it. A test vault put at an older tag (`tests/successor_switches.py`) no longer turns off a successor whose switch is gone.

The bounded-ledger switch subsequently left the list. Every replay reads up to the replayed attempt’s position. The claim-fixes switch stays because retiring it changes the pinned C1/C2 shape of `MasteryConfig`. See [the replay comparisons and pin check](../../reviews/refactor-d7f.md).

## The second floor (2026-12-07)

The owner moved the floor past `mvp-0.71` on 2026-12-07 ("move the floor up"); it is `mvp-0.84`, the lowest tag at which every tag-gated reader of the retired difficulty label is unreachable ([the design](../../reviews/refactor-floor-2-design.md)). The move waits for the owner's `scripts/vault_report.py`, whose default `--floor` is this constant, to show every live vault at or past it, each upgraded with the code before the move.

- **The route gains a hop.** `version_floor.FLOOR_ROUTE` lists `(None, "pre-floor")` and `("mvp-0.58", "pre-floor-mvp-0.84")`; a vault takes every hop from the last one that opens its tag. The orchestrator places the annotated tag `pre-floor-mvp-0.84` on the floor move's first parent and pushes it with the landing. `pre-floor` is never moved or renamed: the code at the new tag names it.
- **The table loses its rows at or below `mvp-0.84`** (26 rows, `mvp-0.59` to `mvp-0.84`), keeping `mvp-0.85` (a whole-vault rebuild), `mvp-0.86` and `mvp-0.87` (projections). The activations only those rows used stay in `ops/upgrades` until the floor's step that removes them; tests that still exercise a removed row put the rows back for themselves (`tests/below_floor_upgrades.py`, like `allow_below_floor` a test-only allowance).
- **Switches.** `facet_diagnostic.canonical_belief_fixes` and `probe.episode.robust_gate_fixes` (`mvp-0.59`) are on the kept-because list until they are retired with their gates; `mastery.irt.difficulty_from_prior` (untagged) goes with the label's code by the owner's decision.
- **Gates.** The floor move removes no gate; the gates at or below `mvp-0.84` go in the steps that follow it, each with its predecessor tests.

## Consequences

- Code that serves only tags below the floor is unreachable for any opened vault, so the gates, kill switches and upgrade links below it can be removed (refactor D3 removed the links; D4 to D7 the gates and switches). Removing them changes nothing for a vault that opens.
- Tests that build a vault below the floor on purpose (upgrade and successor tests, the pinned old-path tests) register it through `tests/helpers.py`'s `allow_below_floor`, the suite's one allowance; `set_algorithm_version` and `pin_old_basic_vault` call it for an old tag. It keeps the root registered and, until that test ends (`tests/conftest.py` closes it), lets any vault open, since such tests also open copies of their vault. Production code never does (`tests/test_version_floor.py`). Retiring old code means emptying that allowance's callers; `docs/reviews/refactor-d1.md` counts them (5,421 test cases in 507 files when the floor landed).
- [[ADR-012 Freeze the compatibility substrate]] is amended: "old vaults stay green" now means vaults at or above the floor. Row readers that read old rows by shape stay (replay reads history written at any tag).

## Enforcement

`tests/test_version_floor.py`: each door, `learnloop upgrade` included, refuses a vault just below the floor with the three parts of the message and the `pre-floor` route; a vault at the floor and at the head opens; a keyless config is refused; a journal below the floor is refused, by the upgrade command too, and one from the floor is still completed; a forced shadow rebuild below the floor is refused; nothing in `src/` or `scripts/` calls the test allowance. `tests/test_upgrades.py`: every row of the upgrade table (jumps refused, journal before publication and publication last, recovery after a death at each point, an idempotent re-run, an old config readable when preparation fails, every opener completing or refusing). See [[Algorithm Versions and Reproducibility#The oldest supported tag]] and [[Algorithm Versions and Reproducibility#The upgrade table]].
