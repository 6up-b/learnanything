---
title: "learnloop.pads.sync"
type: "module-reference"
status: "current"
refactor_status: "ACTIVE"
version: "1.0.0"
source_path: "src/learnloop/pads/sync.py"
source_paths:
  - "src/learnloop/pads/sync.py"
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
  - "learnloop.pads.sync module"
  - "src/learnloop/pads/sync.py"
tags:
  - "docs/module"
  - "architecture/reference"
  - "refactor/active"
  - "layer/domain"
  - "package/learnloop-pads"
---

# `learnloop.pads.sync`

> [!info] Generated source reference
> Facts in this note are generated from the Python AST and repository tests, at the commit in [[Reference/_generated|Generated Reference Provenance]]. Purpose and change guidance are conservative inferences from those facts. Regenerate with `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_generate.py`; do not hand-edit generated sections.

Up: [[Reference/Modules/learnloop/pads/_package|learnloop.pads]] · Root: [[Module Catalog]] · Jump to [[#Public API|API]], [[#Who imports or calls it|callers]], [[#Tests that define behavior|tests]], or [[#Modification guidance|change guidance]].

## Why this module exists

`learnloop.pads.sync` exists within [[Reference/Modules/learnloop/pads/_package|learnloop.pads]] to own the behavior summarized by its module contract: Cross-desk synced / transcluded concept blocks (WB3 WC5, spec §4.5).

The authoritative system-level explanation remains in [[Architecture Overview]]; this note records where this source module participates rather than restating those concepts.

^module-purpose

## Source facts

| Fact | Value |
|---|---|
| Source | [src/learnloop/pads/sync.py](../../../../../../src/learnloop/pads/sync.py) |
| Source lines | 386 |
| Owning package | [[Reference/Modules/learnloop/pads/_package|learnloop.pads]] |
| Architecture layer | `domain` |
| Refactor status | `ACTIVE` |

## Public API

- `create_synced_ref(repository: Any, *, canonical_block_id: str, target_pad_id: str, ref_block_id: str | None=None, target_desk_id: str | None=None, position_key: str | None=None, sync_id: str | None=None, client_id: str='workbench', clock: Any=None) -> dict[str, Any]` ([source](../../../../../../src/learnloop/pads/sync.py), line 58) — Create a ``synced_ref`` block in ``target_pad_id`` synced with ``canonical_block_id``.
- `unlink_sync(repository: Any, *, sync_id: str | None=None, ref_block_id: str | None=None, preserve_local_copy: bool=True, client_id: str='workbench', clock: Any=None) -> dict[str, Any]` ([source](../../../../../../src/learnloop/pads/sync.py), line 138) — Unlink a synced reference; optionally materialize a standalone copy of the canonical block's words.
- `list_sync_peers(repository: Any, block_id: str) -> dict[str, Any]` ([source](../../../../../../src/learnloop/pads/sync.py), line 242) — List the canonical block and every active synced peer across desks.
- `edit_canonical_or_keep_both(repository: Any, *, block_id: str, expected_head: str, body_md: str | None=None, payload: dict[str, Any] | None=None, keep_both: dict[str, Any] | None=None, version_id: str | None=None, client_id: str='workbench', clock: Any=None) -> dict[str, Any]` ([source](../../../../../../src/learnloop/pads/sync.py), line 280) — Edit either a canonical block or any of its ``synced_ref`` peers on the canonical chain.

### Explicit exports

`__all__` declares:

- `create_synced_ref`
- `edit_canonical_or_keep_both`
- `list_sync_peers`
- `unlink_sync`

## Internal implementation anchors

- `_next_position_key(connection: Any, pad_id: str) -> str` ([source](../../../../../../src/learnloop/pads/sync.py), line 22)
- `_key_after(connection: Any, pad_id: str, head: dict[str, Any]) -> str` ([source](../../../../../../src/learnloop/pads/sync.py), line 27)
- `_resolve_root_canonical(connection: Any, block_id: str) -> str` ([source](../../../../../../src/learnloop/pads/sync.py), line 40) — Follow active ``pad_block_syncs`` pointers to the root canonical block id (never chains synced_refs).

## Who imports or calls it

> [!note] Static evidence boundary
> “Calls” below means a direct call through a statically imported name that the AST can resolve. Registry, entry-point, reflection, and string-based dispatch can add runtime consumers.

- [[Reference/Modules/learnloop_sidecar/handlers/pads_v3|learnloop_sidecar.handlers.pads_v3]] — imports `module`; statically calls `create_synced_ref`, `unlink_sync`

## Dependencies

### LearnLoop dependencies

- [[Reference/Modules/learnloop/clock|learnloop.clock]] — imports `utc_now_iso`; calls `utc_now_iso`
- [[Reference/Modules/learnloop/db/stores/pad_reads|learnloop.db.stores.pad_reads]] — imports `module`; calls `head`, `heads`, `pad`, `version`
- [[Reference/Modules/learnloop/db/stores/pads|learnloop.db.stores.pads]] — imports `module`; calls `insert_version`, `touch_pad`
- [[Reference/Modules/learnloop/desks/protocol|learnloop.desks.protocol]] — imports `OpConflict`, `OpRefused`; calls `OpConflict`, `OpRefused`
- [[Reference/Modules/learnloop/ids|learnloop.ids]] — imports `new_ulid`; calls `new_ulid`
- [[Reference/Modules/learnloop/pads/blocks|learnloop.pads.blocks]] — imports `EDITABLE_KINDS`, `key_between`; calls `key_between`

### Platform and third-party dependencies

- Standard library: `__future__`, `typing`
- Third party: none imported directly

## Larger workflow participation

Use this module in context through:

- [[Initialize a Vault]]
- [[Start a Learning Cycle]]

Static participation evidence comes from [[Reference/Modules/learnloop_sidecar/handlers/pads_v3|learnloop_sidecar.handlers.pads_v3]].

The workflow notes own end-to-end sequencing; this reference owns only the module-level source map, contracts, and change surface.

## Tests that define behavior

- [tests/test_wb3_pads_craft.py](../../../../../../tests/test_wb3_pads_craft.py) — direct import
  - `test_pad_block_syncs_edit_routing_keep_both_and_unlink`

## Modification guidance

- Make changes here when the responsibility remains sync within learnloop.pads; otherwise move the behavior to its owning boundary.
- Run the directly importing tests below, then the architecture/import-linter checks when imports or public ownership change.
- Treat `__all__` as an intentional compatibility surface and update consumers and documentation when it changes.

### Regeneration and review checklist

1. Modify [src/learnloop/pads/sync.py](../../../../../../src/learnloop/pads/sync.py) and its owning tests.
2. Regenerate [[Module Catalog]] so imports, symbols, source provenance, and test anchors remain current.
3. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_validate.py`.
4. If ownership or workflow behavior changed, update the linked canonical concept or workflow note—not a duplicate explanation here.
