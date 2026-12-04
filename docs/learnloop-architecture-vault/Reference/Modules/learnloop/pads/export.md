---
title: "learnloop.pads.export"
type: "module-reference"
status: "current"
refactor_status: "ACTIVE"
version: "1.0.0"
source_path: "src/learnloop/pads/export.py"
source_paths:
  - "src/learnloop/pads/export.py"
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
  - "learnloop.pads.export module"
  - "src/learnloop/pads/export.py"
tags:
  - "docs/module"
  - "architecture/reference"
  - "refactor/active"
  - "layer/domain"
  - "package/learnloop-pads"
---

# `learnloop.pads.export`

> [!info] Generated source reference
> Facts in this note are generated from the Python AST and repository tests, at the commit in [[Reference/_generated|Generated Reference Provenance]]. Purpose and change guidance are conservative inferences from those facts. Regenerate with `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_generate.py`; do not hand-edit generated sections.

Up: [[Reference/Modules/learnloop/pads/_package|learnloop.pads]] · Root: [[Module Catalog]] · Jump to [[#Public API|API]], [[#Who imports or calls it|callers]], [[#Tests that define behavior|tests]], or [[#Modification guidance|change guidance]].

## Why this module exists

`learnloop.pads.export` exists within [[Reference/Modules/learnloop/pads/_package|learnloop.pads]] to own the behavior summarized by its module contract: Portable ``Distilled`` pad export with ``learnloop://`` deep links (WB3 WC1, spec §4.1).

The authoritative system-level explanation remains in [[Architecture Overview]]; this note records where this source module participates rather than restating those concepts.

^module-purpose

## Source facts

| Fact | Value |
|---|---|
| Source | [src/learnloop/pads/export.py](../../../../../../src/learnloop/pads/export.py) |
| Source lines | 258 |
| Owning package | [[Reference/Modules/learnloop/pads/_package|learnloop.pads]] |
| Architecture layer | `domain` |
| Refactor status | `ACTIVE` |

## Public API

- `is_distilled_block(head: Mapping[str, Any]) -> bool` ([source](../../../../../../src/learnloop/pads/export.py), line 18) — Whether ``head`` belongs in the pad's ``Distilled`` view / export (strips scratch, tombstones, proposals).
- `source_deep_link(extraction_id: str, span_id: str) -> str` ([source](../../../../../../src/learnloop/pads/export.py), line 44)
- `pad_deep_link(pad_id: str, block_id: str | None=None) -> str` ([source](../../../../../../src/learnloop/pads/export.py), line 48)
- `export_distilled_pad(connection: Any, pad_id: str, format: str='markdown') -> dict[str, Any]` ([source](../../../../../../src/learnloop/pads/export.py), line 239) — Export a pad in ``Distilled`` form as Markdown or Org-mode with clickable ``learnloop://`` links.

### Explicit exports

`__all__` declares:

- `export_distilled_pad`
- `is_distilled_block`
- `pad_deep_link`
- `source_deep_link`

## Internal implementation anchors

- `_format_link(url: str, label: str, fmt: str) -> str` ([source](../../../../../../src/learnloop/pads/export.py), line 52)
- `_escape_table_cell(text: str) -> str` ([source](../../../../../../src/learnloop/pads/export.py), line 58)
- `_resolve_synced_body(connection: Any, head: Mapping[str, Any]) -> tuple[str, str | None, str | None]` ([source](../../../../../../src/learnloop/pads/export.py), line 62)
- `_render_compare_table(payload: Mapping[str, Any], fmt: str, links: list[str]) -> str` ([source](../../../../../../src/learnloop/pads/export.py), line 83)
- `_export_on_connection(connection: Any, pad_id: str, fmt: str) -> dict[str, Any]` ([source](../../../../../../src/learnloop/pads/export.py), line 131)

## Who imports or calls it

> [!note] Static evidence boundary
> “Calls” below means a direct call through a statically imported name that the AST can resolve. Registry, entry-point, reflection, and string-based dispatch can add runtime consumers.

- [[Reference/Modules/learnloop_sidecar/handlers/pads_v3|learnloop_sidecar.handlers.pads_v3]] — imports `module`; statically calls `export_distilled_pad`

## Dependencies

### LearnLoop dependencies

- [[Reference/Modules/learnloop/db/stores/pad_reads|learnloop.db.stores.pad_reads]] — imports `module`; calls `head`, `heads`, `pad`, `standing_anchors_for_blocks`
- [[Reference/Modules/learnloop/pads/blocks|learnloop.pads.blocks]] — imports `PadNotFound`; calls `PadNotFound`
- [[Reference/Modules/learnloop/pads/compare_table|learnloop.pads.compare_table]] — imports `veiled_for_open_check`; calls `veiled_for_open_check`

### Platform and third-party dependencies

- Standard library: `__future__`, `collections`, `contextlib`, `typing`
- Third party: none imported directly

## Larger workflow participation

Use this module in context through:

- [[Initialize a Vault]]
- [[Start a Learning Cycle]]

Static participation evidence comes from [[Reference/Modules/learnloop_sidecar/handlers/pads_v3|learnloop_sidecar.handlers.pads_v3]].

The workflow notes own end-to-end sequencing; this reference owns only the module-level source map, contracts, and change surface.

## Tests that define behavior

- [tests/test_wb3_pads_craft.py](../../../../../../tests/test_wb3_pads_craft.py) — direct import
  - `test_distilled_export_strips_noise_and_emits_deep_links`

## Modification guidance

- Make changes here when the responsibility remains export within learnloop.pads; otherwise move the behavior to its owning boundary.
- Run the directly importing tests below, then the architecture/import-linter checks when imports or public ownership change.
- Treat `__all__` as an intentional compatibility surface and update consumers and documentation when it changes.

### Regeneration and review checklist

1. Modify [src/learnloop/pads/export.py](../../../../../../src/learnloop/pads/export.py) and its owning tests.
2. Regenerate [[Module Catalog]] so imports, symbols, source provenance, and test anchors remain current.
3. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_validate.py`.
4. If ownership or workflow behavior changed, update the linked canonical concept or workflow note—not a duplicate explanation here.
