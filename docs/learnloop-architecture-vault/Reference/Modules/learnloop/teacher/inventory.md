---
title: "learnloop.teacher.inventory"
type: "module-reference"
status: "current"
refactor_status: "ACTIVE"
version: "1.0.0"
source_path: "src/learnloop/teacher/inventory.py"
source_paths:
  - "src/learnloop/teacher/inventory.py"
generated: true
generated_at: "2026-11-02"
package: "learnloop.teacher"
layer: "domain"
concepts:
  - "Architecture Overview"
workflows:
  - "Import Canonical Sources"
  - "Build a Study Map"
aliases:
  - "learnloop.teacher.inventory module"
  - "src/learnloop/teacher/inventory.py"
tags:
  - "docs/module"
  - "architecture/reference"
  - "refactor/active"
  - "layer/domain"
  - "package/learnloop-teacher"
---

# `learnloop.teacher.inventory`

> [!info] Generated source reference
> Facts in this note are generated from the Python AST and repository tests, at the commit in [[Reference/_generated|Generated Reference Provenance]]. Purpose and change guidance are conservative inferences from those facts. Regenerate with `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_generate.py`; do not hand-edit generated sections.

Up: [[Reference/Modules/learnloop/teacher/_package|learnloop.teacher]] · Root: [[Module Catalog]] · Jump to [[#Public API|API]], [[#Who imports or calls it|callers]], [[#Tests that define behavior|tests]], or [[#Modification guidance|change guidance]].

## Why this module exists

`learnloop.teacher.inventory` exists within [[Reference/Modules/learnloop/teacher/_package|learnloop.teacher]] to own the behavior summarized by its module contract: A lesson step's own inventory of the vault's practice items.

The authoritative system-level explanation remains in [[Architecture Overview]]; this note records where this source module participates rather than restating those concepts.

^module-purpose

## Source facts

| Fact | Value |
|---|---|
| Source | [src/learnloop/teacher/inventory.py](../../../../../../src/learnloop/teacher/inventory.py) |
| Source lines | 339 |
| Owning package | [[Reference/Modules/learnloop/teacher/_package|learnloop.teacher]] |
| Architecture layer | `domain` |
| Refactor status | `ACTIVE` |

## Public API

- `class InventoryUnsettled(Exception)` ([source](../../../../../../src/learnloop/teacher/inventory.py), line 56) — Some item file kept changing for the whole admission bound: the inventory cannot be called complete.
  - `__init__(self, files: Sequence[str]) -> None` (line 59; internal)
- `class Entry` ([source](../../../../../../src/learnloop/teacher/inventory.py), line 65) — One item file as last read: the digest of its bytes, the item parsed from them (None when they did not parse), and its status.
- `class StepVault(LoadedVault)` ([source](../../../../../../src/learnloop/teacher/inventory.py), line 76) — A step's vault: the host's vault for everything but items, which come from the step's own inventory.
- `class Inventory` ([source](../../../../../../src/learnloop/teacher/inventory.py), line 82)
  - `__init__(self, base: LoadedVault) -> None` (line 83; internal)
  - `_listing(self) -> list[Path]` (line 99; internal)
  - `_bytes(path: Path) -> tuple[bytes, bytes] | None` (line 103; internal)
  - `_parse(self, path: Path, data: bytes, digest: bytes) -> Entry` (line 113; internal)
  - `_read(self, path: Path) -> Entry | None` (line 125; internal)
  - `admit(self, *, wait_s: float, refuse: bool) -> None` (line 131; public) — Read every item file; settle those that did not parse within one bound for the whole read (``wait_s`` from now).
  - `refresh(self) -> None` (line 172; public) — Read every item file again; parse only the files whose bytes changed.
  - `_settle(self, path: Path, first: Entry) -> Entry | None` (line 196; internal) — A changed file that did not parse, read again within the loader's own retry allowance: parsed, or the same bytes twice (settled invalid); None when it kept changing.
  - `_rebuild(self) -> None` (line 211; internal)
  - `add_item(self, item: PracticeItem) -> None` (line 232; public) — An item the step wrote itself, known before its file is read back by the next refresh.
- `admit(base: LoadedVault, *, wait_s: float | None=None) -> StepVault` ([source](../../../../../../src/learnloop/teacher/inventory.py), line 247) — A step's vault with a complete item inventory read from the files now.
- `read_items(base: LoadedVault) -> StepVault` ([source](../../../../../../src/learnloop/teacher/inventory.py), line 258) — An item-only read for a caller outside a step (a boundary, a screen job): never refuses; a file that does not settle at once is left out, as a loader leaves out a file it cannot read.
- `at_boundary(vault: LoadedVault) -> LoadedVault` ([source](../../../../../../src/learnloop/teacher/inventory.py), line 267) — The vault a display or accounting boundary reads: a step's vault refreshed in place (one fixed view until its next boundary), or, outside a step, a fresh item-only read.
- `pinned(vault: LoadedVault) -> LoadedVault` ([source](../../../../../../src/learnloop/teacher/inventory.py), line 278) — The items as ``vault`` holds them now, fixed: a later boundary refreshes a step's vault in place, and an answer must be graded and applied against the revision it was graded on, not one that appeared during the grader's wait.
- `retained_items(vault: LoadedVault) -> list[PracticeItem]` ([source](../../../../../../src/learnloop/teacher/inventory.py), line 287) — Revisions a step's inventory held that no current file owns: guarded and accounted, never candidates.
- `add_item(vault: LoadedVault, item: PracticeItem) -> None` ([source](../../../../../../src/learnloop/teacher/inventory.py), line 294) — Record an item the step just wrote.
- `with_learning_objects(vault: LoadedVault, learning_object_ids: Iterable[str]) -> LoadedVault` ([source](../../../../../../src/learnloop/teacher/inventory.py), line 302) — ``vault`` with the learning objects the step created (and the concepts file they were written beside) read from their files.
- `learning_object_file(root: Path, learning_object_id: str) -> Path | None` ([source](../../../../../../src/learnloop/teacher/inventory.py), line 324) — The file a learning object is written in, found by its id (the writers' own lookup).

### Module constants

- `UNSETTLED_CODE` ([src/learnloop/teacher/inventory.py](../../../../../../src/learnloop/teacher/inventory.py), line 49)
- `UNSETTLED_MESSAGE` ([src/learnloop/teacher/inventory.py](../../../../../../src/learnloop/teacher/inventory.py), line 50)
- `CURRENT` ([src/learnloop/teacher/inventory.py](../../../../../../src/learnloop/teacher/inventory.py), line 52)
- `INVALID` ([src/learnloop/teacher/inventory.py](../../../../../../src/learnloop/teacher/inventory.py), line 53)

### Explicit exports

`__all__` declares:

- `CURRENT`
- `INVALID`
- `UNSETTLED_CODE`
- `UNSETTLED_MESSAGE`
- `Entry`
- `Inventory`
- `InventoryUnsettled`
- `StepVault`
- `add_item`
- `admit`
- `at_boundary`
- `pinned`
- `learning_object_file`
- `read_items`
- `retained_items`
- `with_learning_objects`

## Internal implementation anchors

- `_relative(root: Path, path: Path) -> str` ([source](../../../../../../src/learnloop/teacher/inventory.py), line 240)
- `_copy(base: LoadedVault) -> LoadedVault` ([source](../../../../../../src/learnloop/teacher/inventory.py), line 331)

## Who imports or calls it

> [!note] Static evidence boundary
> “Calls” below means a direct call through a statically imported name that the AST can resolve. Registry, entry-point, reflection, and string-based dispatch can add runtime consumers.

- [[Reference/Modules/learnloop/followup_run/lesson_delayed|learnloop.followup_run.lesson_delayed]] — imports `module`; statically calls `at_boundary`
- [[Reference/Modules/learnloop/teacher/boundary_debts|learnloop.teacher.boundary_debts]] — imports `module`; statically calls `at_boundary`
- [[Reference/Modules/learnloop/teacher/delayed_drain|learnloop.teacher.delayed_drain]] — imports `module`; statically calls `add_item`
- [[Reference/Modules/learnloop/teacher/guards|learnloop.teacher.guards]] — imports `retained_items`; statically calls `retained_items`
- [[Reference/Modules/learnloop/teacher/probes|learnloop.teacher.probes]] — imports `module`; statically calls `at_boundary`, `pinned`
- [[Reference/Modules/learnloop/teacher/service|learnloop.teacher.service]] — imports `module`; statically calls `add_item`, `admit`, `at_boundary`, `learning_object_file`, `pinned`, `retained_items`, `with_learning_objects`
- [[Reference/Modules/learnloop/teacher/topics|learnloop.teacher.topics]] — imports `module`; statically calls `with_learning_objects`

## Dependencies

### LearnLoop dependencies

- [[Reference/Modules/learnloop/teacher/step_lock|learnloop.teacher.step_lock]] — imports `ADMISSION_WAIT_S`
- [[Reference/Modules/learnloop/vault/loader|learnloop.vault.loader]] — imports `SETTLE_ATTEMPTS`, `SETTLE_PAUSE_SECONDS`, `load_concepts_file`, `load_learning_object_file`, `load_practice_item_file`, `subject_directories`; calls `load_concepts_file`, `load_learning_object_file`, `load_practice_item_file`, `subject_directories`
- [[Reference/Modules/learnloop/vault/models|learnloop.vault.models]] — imports `LoadedVault`, `PracticeItem`; calls `LoadedVault`
- [[Reference/Modules/learnloop/vault/paths|learnloop.vault.paths]] — imports `VaultPaths`; calls `VaultPaths`
- [[Reference/Modules/learnloop/vault/yaml_io|learnloop.vault.yaml_io]] — imports `read_yaml_text`; calls `read_yaml_text`

### Platform and third-party dependencies

- Standard library: `__future__`, `collections`, `dataclasses`, `hashlib`, `pathlib`, `time`, `typing`
- Third party: none imported directly

## Larger workflow participation

Use this module in context through:

- [[Import Canonical Sources]]
- [[Build a Study Map]]

Static participation evidence comes from [[Reference/Modules/learnloop/followup_run/lesson_delayed|learnloop.followup_run.lesson_delayed]], [[Reference/Modules/learnloop/teacher/boundary_debts|learnloop.teacher.boundary_debts]], [[Reference/Modules/learnloop/teacher/delayed_drain|learnloop.teacher.delayed_drain]], [[Reference/Modules/learnloop/teacher/guards|learnloop.teacher.guards]], [[Reference/Modules/learnloop/teacher/probes|learnloop.teacher.probes]] and 2 more.

The workflow notes own end-to-end sequencing; this reference owns only the module-level source map, contracts, and change surface.

## Tests that define behavior

- [tests/test_lesson_steps_ls5.py](../../../../../../tests/test_lesson_steps_ls5.py) — direct import
  - `test_ls5_6_each_teacher_answers_guards_and_reveal_rows_read_one_view_refreshed_after_it_returned`
  - `test_ls5_7_a_file_changing_at_a_refresh_stays_current_in_its_previous_revision`
  - `test_ls5_7_an_item_file_that_keeps_changing_refuses_the_admission_with_nothing_written`
  - `test_ls5_7_standalone_boundary_reads_happen_outside_the_write_transaction`
  - `test_ls5_7_the_admission_bound_covers_the_whole_effort`
  - `test_ls5_7_the_admission_bound_is_checked_between_retry_entries`
  - `test_ls5_8_a_pending_inputs_retry_refused_unsettled_stays_pending_and_its_discard_releases_it`
  - `test_ls5_8_a_refresh_changes_neither_the_hosts_map_nor_item_state`
  - `test_ls5_8_a_retained_revision_is_accounted_by_a_later_display`
  - `test_ls5_8_a_settling_reread_records_its_own_digest_with_its_own_item`
  - `test_ls5_8_deleted_replaced_and_invalidated_items_are_retained_never_candidates_and_recover`
  - `test_ls5_9_views_that_account_nothing_skip_the_item_read`

## Modification guidance

- Make changes here when the responsibility remains inventory within learnloop.teacher; otherwise move the behavior to its owning boundary.
- Run the directly importing tests below, then the architecture/import-linter checks when imports or public ownership change.
- Treat `__all__` as an intentional compatibility surface and update consumers and documentation when it changes.

### Regeneration and review checklist

1. Modify [src/learnloop/teacher/inventory.py](../../../../../../src/learnloop/teacher/inventory.py) and its owning tests.
2. Regenerate [[Module Catalog]] so imports, symbols, source provenance, and test anchors remain current.
3. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_validate.py`.
4. If ownership or workflow behavior changed, update the linked canonical concept or workflow note—not a duplicate explanation here.
