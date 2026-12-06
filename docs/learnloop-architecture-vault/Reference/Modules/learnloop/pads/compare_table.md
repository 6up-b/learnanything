---
title: "learnloop.pads.compare_table"
type: "module-reference"
status: "current"
refactor_status: "ACTIVE"
version: "1.0.0"
source_path: "src/learnloop/pads/compare_table.py"
source_paths:
  - "src/learnloop/pads/compare_table.py"
generated: true
generated_at: "2026-11-02"
package: "learnloop.pads"
layer: "domain"
concepts:
  - "Architecture Overview"
workflows:
  - "Initialize a Vault"
  - "Start a Learning Cycle"
aliases:
  - "learnloop.pads.compare_table module"
  - "src/learnloop/pads/compare_table.py"
tags:
  - "docs/module"
  - "architecture/reference"
  - "refactor/active"
  - "layer/domain"
  - "package/learnloop-pads"
---

# `learnloop.pads.compare_table`

> [!info] Generated source reference
> Facts in this note are generated from the Python AST and repository tests, at the commit in [[Reference/_generated|Generated Reference Provenance]]. Purpose and change guidance are conservative inferences from those facts. Regenerate with `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_generate.py`; do not hand-edit generated sections.

Up: [[Reference/Modules/learnloop/pads/_package|learnloop.pads]] · Root: [[Module Catalog]] · Jump to [[#Public API|API]], [[#Who imports or calls it|callers]], [[#Tests that define behavior|tests]], or [[#Modification guidance|change guidance]].

## Why this module exists

`learnloop.pads.compare_table` exists within [[Reference/Modules/learnloop/pads/_package|learnloop.pads]] to own the behavior summarized by its module contract: Living ``compare_table`` scratchpad blocks (WB3 WC1, spec §4.1).

The authoritative system-level explanation remains in [[Architecture Overview]]; this note records where this source module participates rather than restating those concepts.

^module-purpose

## Source facts

| Fact | Value |
|---|---|
| Source | [src/learnloop/pads/compare_table.py](../../../../../../src/learnloop/pads/compare_table.py) |
| Source lines | 518 |
| Owning package | [[Reference/Modules/learnloop/pads/_package|learnloop.pads]] |
| Architecture layer | `domain` |
| Refactor status | `ACTIVE` |

## Public API

- `sync_cell_anchors(connection: Any, *, block_id: str, payload: Mapping[str, Any], now: str) -> dict[str, Any]` ([source](../../../../../../src/learnloop/pads/compare_table.py), line 139) — Synchronize ``pad_block_anchors`` with every source cell's ``(extraction_id, span_id)``.
- `create_from_compare(repository: Any, *, pad_id: str, columns: list[dict[str, Any]], rows: list[Mapping[str, Any]], block_id: str | None=None, version_id: str | None=None, position_key: str | None=None, title: str='', provenance: str='learner', client_id: str='workbench', clock: Any=None) -> dict[str, Any]` ([source](../../../../../../src/learnloop/pads/compare_table.py), line 203) — Create a living ``compare_table`` block from a comparison or staged clips.
- `add_source(repository: Any, *, pad_id: str, block_id: str, expected_head: str | None, extraction_id: str, title: str, col_id: str | None=None, source_id: str | None=None, cells_by_row: Mapping[str, Mapping[str, Any]] | None=None, cell_filler: CellFiller | None=None, client_id: str='workbench', clock: Any=None) -> dict[str, Any]` ([source](../../../../../../src/learnloop/pads/compare_table.py), line 257) — ``+ book``: append a new source column without mutating existing columns or ``› you`` cells.
- `add_row(repository: Any, *, pad_id: str, block_id: str, expected_head: str | None, prompt: str, prompt_provenance: str='unknown', row_id: str | None=None, cells: Mapping[str, Mapping[str, Any]] | None=None, cell_filler: CellFiller | None=None, client_id: str='workbench', clock: Any=None) -> dict[str, Any]` ([source](../../../../../../src/learnloop/pads/compare_table.py), line 310) — ``+ point``: append a new comparison row and populate only that row.
- `refresh_cell(repository: Any, *, pad_id: str, block_id: str, expected_head: str | None, row_id: str, col_id: str, cell_data: Mapping[str, Any] | None=None, cell_filler: CellFiller | None=None, client_id: str='workbench', clock: Any=None) -> dict[str, Any]` ([source](../../../../../../src/learnloop/pads/compare_table.py), line 367) — ``↻``: regenerate only ``(row_id, col_id)``; never mutates other cells or ``› you`` columns.
- `active_veiled_spans(connection: Any) -> tuple[set[tuple[str, str]], set[str]]` ([source](../../../../../../src/learnloop/pads/compare_table.py), line 411) — Read any open inline cold check's veiled ``(extraction_id, span_id)`` pairs and whole-extraction veils.
- `veil_compare_table_for_check(payload: Mapping[str, Any], veiled_spans: Iterable[tuple[str, str]] | Iterable[Mapping[str, Any]], *, veiled_extractions: Iterable[str]=()) -> dict[str, Any]` ([source](../../../../../../src/learnloop/pads/compare_table.py), line 434) — Return a copy of ``payload`` with any source cell overlapping ``veiled_spans`` (or ``veiled_extractions``) veiled in place during an open cold check.
- `veiled_for_open_check(connection: Any, payload: Mapping[str, Any]) -> Mapping[str, Any]` ([source](../../../../../../src/learnloop/pads/compare_table.py), line 496) — ``payload`` as a reader may see it now: with an inline check open, every source cell its veil sets cover is veiled (:func:`veil_compare_table_for_check`); with none open, unchanged.

### Module constants

- `PROMPT_PROVENANCES` ([src/learnloop/pads/compare_table.py](../../../../../../src/learnloop/pads/compare_table.py), line 33)

### Explicit exports

`__all__` declares:

- `PROMPT_PROVENANCES`
- `VEILED_PLACEHOLDER`
- `active_veiled_spans`
- `add_row`
- `add_source`
- `create_from_compare`
- `refresh_cell`
- `sync_cell_anchors`
- `veil_compare_table_for_check`
- `veiled_for_open_check`

## Internal implementation anchors

- `_prompt_provenance(value: Any) -> str` ([source](../../../../../../src/learnloop/pads/compare_table.py), line 36)
- `_next_position_key(connection: Any, pad_id: str) -> str` ([source](../../../../../../src/learnloop/pads/compare_table.py), line 41)
- `_ensure_you_column(columns: list[dict[str, Any]]) -> list[dict[str, Any]]` ([source](../../../../../../src/learnloop/pads/compare_table.py), line 46)
- `_normalize_rows(rows: list[Mapping[str, Any]], columns: list[dict[str, Any]], now: str) -> list[dict[str, Any]]` ([source](../../../../../../src/learnloop/pads/compare_table.py), line 70)
- `_default_cell_filler(prompt: str, extraction_id: str, title: str) -> dict[str, Any]` ([source](../../../../../../src/learnloop/pads/compare_table.py), line 97)
- `_collect_source_anchors(payload: Mapping[str, Any]) -> dict[tuple[str, str], dict[str, Any]]` ([source](../../../../../../src/learnloop/pads/compare_table.py), line 107) — Collect every ``(extraction_id, span_id) -> anchor`` referenced by source cells.
- `_require_compare_table_head(connection: Any, pad_id: str, block_id: str, expected_head: str | None) -> dict[str, Any]` ([source](../../../../../../src/learnloop/pads/compare_table.py), line 166)
- `_append_table_version(connection: Any, head: Mapping[str, Any], payload: dict[str, Any], *, client_id: str, now: str, version_id: str | None=None) -> dict[str, Any]` ([source](../../../../../../src/learnloop/pads/compare_table.py), line 179)

## Who imports or calls it

> [!note] Static evidence boundary
> “Calls” below means a direct call through a statically imported name that the AST can resolve. Registry, entry-point, reflection, and string-based dispatch can add runtime consumers.

- [[Reference/Modules/learnloop/pads/export|learnloop.pads.export]] — imports `veiled_for_open_check`; statically calls `veiled_for_open_check`
- [[Reference/Modules/learnloop_sidecar/check_door|learnloop_sidecar.check_door]] — imports `veil_compare_table_for_check`; statically calls `veil_compare_table_for_check`
- [[Reference/Modules/learnloop_sidecar/handlers/pads|learnloop_sidecar.handlers.pads]] — imports `module`; statically calls `veiled_for_open_check`
- [[Reference/Modules/learnloop_sidecar/handlers/pads_v3|learnloop_sidecar.handlers.pads_v3]] — imports `module`; statically calls `add_row`, `add_source`, `create_from_compare`, `refresh_cell`, `veiled_for_open_check`

## Dependencies

### LearnLoop dependencies

- [[Reference/Modules/learnloop/clock|learnloop.clock]] — imports `utc_now_iso`; calls `utc_now_iso`
- [[Reference/Modules/learnloop/db/stores/check_administrations|learnloop.db.stores.check_administrations]] — imports `module`; calls `open_administration`, `table_present`, `veil_sets`
- [[Reference/Modules/learnloop/db/stores/pad_reads|learnloop.db.stores.pad_reads]] — imports `module`; calls `head`, `heads`, `pad`, `standing_anchors_for_blocks`
- [[Reference/Modules/learnloop/db/stores/pads|learnloop.db.stores.pads]] — imports `module`; calls `insert_anchor_event`, `insert_version`, `touch_pad`
- [[Reference/Modules/learnloop/desks/protocol|learnloop.desks.protocol]] — imports `OpConflict`, `OpRefused`; calls `OpConflict`, `OpRefused`
- [[Reference/Modules/learnloop/ids|learnloop.ids]] — imports `new_ulid`; calls `new_ulid`
- [[Reference/Modules/learnloop/pads/blocks|learnloop.pads.blocks]] — imports `key_between`; calls `key_between`
- [[Reference/Modules/learnloop/pads/veil_marks|learnloop.pads.veil_marks]] — imports `VEILED_PLACEHOLDER`

### Platform and third-party dependencies

- Standard library: `__future__`, `collections`, `copy`, `typing`
- Third party: none imported directly

## Larger workflow participation

Use this module in context through:

- [[Initialize a Vault]]
- [[Start a Learning Cycle]]

Static participation evidence comes from [[Reference/Modules/learnloop/pads/export|learnloop.pads.export]], [[Reference/Modules/learnloop_sidecar/check_door|learnloop_sidecar.check_door]], [[Reference/Modules/learnloop_sidecar/handlers/pads|learnloop_sidecar.handlers.pads]], [[Reference/Modules/learnloop_sidecar/handlers/pads_v3|learnloop_sidecar.handlers.pads_v3]].

The workflow notes own end-to-end sequencing; this reference owns only the module-level source map, contracts, and change surface.

## Tests that define behavior

- [tests/test_compare_table_quotes_and_provenance.py](../../../../../../tests/test_compare_table_quotes_and_provenance.py) — direct import
  - `test_a_row_without_provenance_is_not_the_learners_words`
  - `test_an_added_row_without_provenance_is_unknown`
  - `test_two_windows_writing_different_cells_both_land`
- [tests/test_wb3_pads_craft.py](../../../../../../tests/test_wb3_pads_craft.py) — direct import
  - `test_compare_table_crud_anchor_sync_and_veiling`
  - `test_compare_table_emission_firewall_only_emits_learner_you_and_prompts`

## Modification guidance

- Make changes here when the responsibility remains compare table within learnloop.pads; otherwise move the behavior to its owning boundary.
- Run the directly importing tests below, then the architecture/import-linter checks when imports or public ownership change.
- Treat `__all__` as an intentional compatibility surface and update consumers and documentation when it changes.

### Regeneration and review checklist

1. Modify [src/learnloop/pads/compare_table.py](../../../../../../src/learnloop/pads/compare_table.py) and its owning tests.
2. Regenerate [[Module Catalog]] so imports, symbols, source provenance, and test anchors remain current.
3. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_validate.py`.
4. If ownership or workflow behavior changed, update the linked canonical concept or workflow note—not a duplicate explanation here.
