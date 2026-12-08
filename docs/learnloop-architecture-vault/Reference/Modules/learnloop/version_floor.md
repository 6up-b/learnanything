---
title: "learnloop.version_floor"
type: "module-reference"
status: "current"
refactor_status: "ACTIVE"
version: "1.0.0"
source_path: "src/learnloop/version_floor.py"
source_paths:
  - "src/learnloop/version_floor.py"
generated: true
generated_at: "2026-11-02"
package: "learnloop"
layer: "domain"
concepts:
  - "Architecture Overview"
workflows:
  - "Initialize a Vault"
  - "Start a Learning Cycle"
aliases:
  - "learnloop.version_floor module"
  - "src/learnloop/version_floor.py"
tags:
  - "docs/module"
  - "architecture/reference"
  - "refactor/active"
  - "layer/domain"
  - "package/learnloop"
---

# `learnloop.version_floor`

> [!info] Generated source reference
> Facts in this note are generated from the Python AST and repository tests, at the commit in [[Reference/_generated|Generated Reference Provenance]]. Purpose and change guidance are conservative inferences from those facts. Regenerate with `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_generate.py`; do not hand-edit generated sections.

Up: [[Reference/Modules/learnloop/_package|learnloop]] · Root: [[Module Catalog]] · Jump to [[#Public API|API]], [[#Who imports or calls it|callers]], [[#Tests that define behavior|tests]], or [[#Modification guidance|change guidance]].

## Why this module exists

`learnloop.version_floor` exists within [[Reference/Modules/learnloop/_package|learnloop]] to own the behavior summarized by its module contract: The oldest supported tag: a vault below it is refused where it is opened.

The authoritative system-level explanation remains in [[Architecture Overview]]; this note records where this source module participates rather than restating those concepts.

^module-purpose

## Source facts

| Fact | Value |
|---|---|
| Source | [src/learnloop/version_floor.py](../../../../../src/learnloop/version_floor.py) |
| Source lines | 294 |
| Owning package | [[Reference/Modules/learnloop/_package|learnloop]] |
| Architecture layer | `domain` |
| Refactor status | `ACTIVE` |

## Public API

- `is_below_floor(tag: str | None) -> bool` ([source](../../../../../src/learnloop/version_floor.py), line 92) — Whether a vault at ``tag`` is below the floor.
- `is_unknown(tag: str | None) -> bool` ([source](../../../../../src/learnloop/version_floor.py), line 105) — Whether ``tag`` is one this code does not know: named, not below the floor, and not in the chain.
- `refused_tag(tag: str | None) -> bool` ([source](../../../../../src/learnloop/version_floor.py), line 111) — Whether a vault at ``tag`` is refused: below the floor (or no tag), or a tag this code does not know.
- `route_tags(tag: str | None) -> tuple[str, ...]` ([source](../../../../../src/learnloop/version_floor.py), line 123) — The git tags a vault at ``tag`` goes through, oldest first: every hop from the last one that opens its tag.
- `upgrade_commands(vault_root: Path, tag: str | None) -> tuple[str, ...]` ([source](../../../../../src/learnloop/version_floor.py), line 134) — The commands that bring a vault at ``tag`` to the floor, in order, run in a LearnLoop checkout.
- `class BelowOldestSupported(RuntimeError)` ([source](../../../../../src/learnloop/version_floor.py), line 167) — A vault (or an unfinished upgrade's journal) below the oldest supported tag: it is not opened.
  - `__init__(self, vault_root: Path, tag: str | None, *, journal: tuple[str, str] | None=None, guard_required: bool=False) -> None` (line 170; internal)
  - `_message(self) -> str` (line 183; internal)
- `class UnknownAlgorithmVersion(BelowOldestSupported)` ([source](../../../../../src/learnloop/version_floor.py), line 210) — A vault (or an unfinished upgrade's journal) at a tag this code does not know: it is not opened.
  - `__init__(self, vault_root: Path, tag: str | None, *, journal: tuple[str, str] | None=None) -> None` (line 214; internal)
  - `_message(self) -> str` (line 223; internal)
- `may_open_below_floor(vault_root: Path) -> bool` ([source](../../../../../src/learnloop/version_floor.py), line 234) — Whether this vault opens below the floor here: only a test that built it on purpose (or its copies).
- `refuse_below_floor(vault_root: Path, config) -> None` ([source](../../../../../src/learnloop/version_floor.py), line 240) — Raise :class:`BelowOldestSupported` if the vault's config (a ``LearnLoopConfig`` loaded from its ``learnloop.toml``) is below the floor, or names no tag, unless this vault may be opened anyway.
- `refuse_journal_below_floor(vault_root: Path, predecessor: str, target: str) -> None` ([source](../../../../../src/learnloop/version_floor.py), line 255) — Raise :class:`BelowOldestSupported` for a journalled upgrade from below the floor, unless allowed.
- `allow_below_floor_in_tests(vault_root: Path) -> None` ([source](../../../../../src/learnloop/version_floor.py), line 264) — Let a test's vault below the floor, and for the rest of that test any vault, open (``tests/helpers.py``'s ``allow_below_floor`` only).
- `end_test_allowance() -> None` ([source](../../../../../src/learnloop/version_floor.py), line 272) — Close the running test's allowance (``tests/conftest.py``, after each test).

### Module constants

- `_TAG` ([src/learnloop/version_floor.py](../../../../../src/learnloop/version_floor.py), line 56)
- `PRE_FLOOR_TAG` ([src/learnloop/version_floor.py](../../../../../src/learnloop/version_floor.py), line 59)
- `SECOND_FLOOR_TAG` ([src/learnloop/version_floor.py](../../../../../src/learnloop/version_floor.py), line 63)
- `FLOOR_ROUTE` ([src/learnloop/version_floor.py](../../../../../src/learnloop/version_floor.py), line 68)
- `_PRE_CHAIN_STEPS` ([src/learnloop/version_floor.py](../../../../../src/learnloop/version_floor.py), line 75)
- `_TEST_ROOTS` ([src/learnloop/version_floor.py](../../../../../src/learnloop/version_floor.py), line 80)
- `_TEST_OPEN` ([src/learnloop/version_floor.py](../../../../../src/learnloop/version_floor.py), line 84)
- `_GUARDED_TAG` ([src/learnloop/version_floor.py](../../../../../src/learnloop/version_floor.py), line 158)
- `_GUARD_ROUTE` ([src/learnloop/version_floor.py](../../../../../src/learnloop/version_floor.py), line 159)

### Explicit exports

`__all__` declares:

- `FLOOR_ROUTE`
- `PRE_FLOOR_TAG`
- `SECOND_FLOOR_TAG`
- `BelowOldestSupported`
- `UnknownAlgorithmVersion`
- `allow_below_floor_in_tests`
- `end_test_allowance`
- `is_below_floor`
- `is_unknown`
- `may_open_below_floor`
- `refuse_below_floor`
- `refuse_journal_below_floor`
- `refused_tag`
- `route_tags`
- `upgrade_commands`

## Internal implementation anchors

- `_number(tag: str) -> int | None` ([source](../../../../../src/learnloop/version_floor.py), line 87)
- `_worktree(git_tag: str) -> str` ([source](../../../../../src/learnloop/version_floor.py), line 117) — Where a hop checks its code out: beside the LearnLoop checkout its commands run in.

## Who imports or calls it

> [!note] Static evidence boundary
> “Calls” below means a direct call through a statically imported name that the AST can resolve. Registry, entry-point, reflection, and string-based dispatch can add runtime consumers.

- [[Reference/Modules/learnloop/activation_journal|learnloop.activation_journal]] — imports `refuse_journal_below_floor`; statically calls `refuse_journal_below_floor`
- [[Reference/Modules/learnloop/cli/app|learnloop.cli.app]] — imports `route_tags`; statically calls `route_tags`
- [[Reference/Modules/learnloop/ops/doctor|learnloop.ops.doctor]] — imports `refuse_below_floor`; statically calls `refuse_below_floor`
- [[Reference/Modules/learnloop/ops/upgrades|learnloop.ops.upgrades]] — imports `BelowOldestSupported`, `refuse_journal_below_floor`; statically calls `refuse_journal_below_floor`
- [[Reference/Modules/learnloop/remote/runtime|learnloop.remote.runtime]] — imports `BelowOldestSupported`
- [[Reference/Modules/learnloop/substrate/shadow_rebuild|learnloop.substrate.shadow_rebuild]] — imports `is_below_floor`, `is_unknown`, `may_open_below_floor`; statically calls `is_below_floor`, `is_unknown`, `may_open_below_floor`
- [[Reference/Modules/learnloop/vault/loader|learnloop.vault.loader]] — imports `refuse_below_floor`; statically calls `refuse_below_floor`
- [[Reference/Modules/learnloop_sidecar/context|learnloop_sidecar.context]] — imports `BelowOldestSupported`

## Dependencies

### LearnLoop dependencies

- [[Reference/Modules/learnloop/algorithm_versions|learnloop.algorithm_versions]] — imports `FIGURE_WAIT_ALGORITHM_VERSION`, `LATEST_ALGORITHM_VERSION`, `OLDEST_SUPPORTED`, `RECURRENCE_GROUP_ALGORITHM_VERSION`, `SUCCESSOR_CHAIN`

### Platform and third-party dependencies

- Standard library: `__future__`, `pathlib`, `re`, `shlex`
- Third party: none imported directly

## Larger workflow participation

Use this module in context through:

- [[Initialize a Vault]]
- [[Start a Learning Cycle]]

Static participation evidence comes from [[Reference/Modules/learnloop/activation_journal|learnloop.activation_journal]], [[Reference/Modules/learnloop/cli/app|learnloop.cli.app]], [[Reference/Modules/learnloop/ops/doctor|learnloop.ops.doctor]], [[Reference/Modules/learnloop/ops/upgrades|learnloop.ops.upgrades]], [[Reference/Modules/learnloop/remote/runtime|learnloop.remote.runtime]] and 3 more.

The workflow notes own end-to-end sequencing; this reference owns only the module-level source map, contracts, and change surface.

## Tests that define behavior

- [tests/conftest.py](../../../../../tests/conftest.py) — direct import
- [tests/followups_nov2_help_fold_helpers.py](../../../../../tests/followups_nov2_help_fold_helpers.py) — direct import
- [tests/helpers.py](../../../../../tests/helpers.py) — direct import
- [tests/serve_eligibility_helpers.py](../../../../../tests/serve_eligibility_helpers.py) — direct import
- [tests/successor_switches.py](../../../../../tests/successor_switches.py) — direct import
- [tests/test_sidecar_stops_serving.py](../../../../../tests/test_sidecar_stops_serving.py) — direct import
  - `test_a_reload_refused_below_the_floor_stops_serving_until_a_load_succeeds`
- [tests/test_upgrades.py](../../../../../tests/test_upgrades.py) — direct import
  - `test_a_jump_is_refused_and_nothing_changes`
  - `test_a_target_the_table_has_no_row_for_is_refused_before_any_step`
- [tests/test_version_floor.py](../../../../../tests/test_version_floor.py) — direct import
  - `test_a_journal_naming_a_link_below_the_floor_is_refused`
  - `test_a_journal_naming_a_link_this_code_does_not_know_is_refused`
  - `test_a_vault_whose_config_names_no_tag_is_refused`
  - `test_below_the_first_floor_the_commands_run_pre_floor_through_its_steps_then_the_second_floor`
  - `test_from_the_first_floor_the_commands_run_the_second_floors_code_alone`
  - `test_the_floor_is_a_tag_of_the_chain_and_the_chain_counts_up`
  - `test_the_refusal_text_for_a_vault_below_the_first_floor_names_both_tags`
  - `test_the_refusal_text_for_a_vault_between_the_floors`
  - `test_the_route_ends_at_the_floor_this_code_opens`
  - `test_the_route_names_what_works_at_pre_floor_for_a_required_guard`
  - `test_the_suites_allowance_opens_any_vault_until_the_test_ends`
- [tests/ux_phase1_support.py](../../../../../tests/ux_phase1_support.py) — direct import

## Modification guidance

- Make changes here when the responsibility remains version floor within learnloop; otherwise move the behavior to its owning boundary.
- Run the directly importing tests below, then the architecture/import-linter checks when imports or public ownership change.
- Treat `__all__` as an intentional compatibility surface and update consumers and documentation when it changes.

### Regeneration and review checklist

1. Modify [src/learnloop/version_floor.py](../../../../../src/learnloop/version_floor.py) and its owning tests.
2. Regenerate [[Module Catalog]] so imports, symbols, source provenance, and test anchors remain current.
3. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_validate.py`.
4. If ownership or workflow behavior changed, update the linked canonical concept or workflow note—not a duplicate explanation here.
