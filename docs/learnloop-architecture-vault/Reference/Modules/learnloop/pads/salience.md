---
title: "learnloop.pads.salience"
type: "module-reference"
status: "current"
refactor_status: "ACTIVE"
version: "1.0.0"
source_path: "src/learnloop/pads/salience.py"
source_paths:
  - "src/learnloop/pads/salience.py"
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
  - "learnloop.pads.salience module"
  - "src/learnloop/pads/salience.py"
tags:
  - "docs/module"
  - "architecture/reference"
  - "refactor/active"
  - "layer/domain"
  - "package/learnloop-pads"
---

# `learnloop.pads.salience`

> [!info] Generated source reference
> Facts in this note are generated from the Python AST and repository tests, at the commit in [[Reference/_generated|Generated Reference Provenance]]. Purpose and change guidance are conservative inferences from those facts. Regenerate with `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_generate.py`; do not hand-edit generated sections.

Up: [[Reference/Modules/learnloop/pads/_package|learnloop.pads]] · Root: [[Module Catalog]] · Jump to [[#Public API|API]], [[#Who imports or calls it|callers]], [[#Tests that define behavior|tests]], or [[#Modification guidance|change guidance]].

## Why this module exists

`learnloop.pads.salience` exists within [[Reference/Modules/learnloop/pads/_package|learnloop.pads]] to own the behavior summarized by its module contract: Zero-typing Salience Clicker (``*``) pre-funnel (WB3 WC4, spec §4.4).

The authoritative system-level explanation remains in [[Architecture Overview]]; this note records where this source module participates rather than restating those concepts.

^module-purpose

## Source facts

| Fact | Value |
|---|---|
| Source | [src/learnloop/pads/salience.py](../../../../../../src/learnloop/pads/salience.py) |
| Source lines | 385 |
| Owning package | [[Reference/Modules/learnloop/pads/_package|learnloop.pads]] |
| Architecture layer | `domain` |
| Refactor status | `ACTIVE` |

## Public API

- `drop_salience_mark(repository: Any, *, source_id: str, extraction_id: str, span_id: str, revision_id: str='', quote: str='', desk_id: str | None=None, session_id: str | None=None, video_timestamp: float | None=None, client_idempotency_key: str | None=None, clock: Any=None) -> dict[str, Any]` ([source](../../../../../../src/learnloop/pads/salience.py), line 50) — Drop a quiet ``annotation_type='salience'`` mark (idempotent when ``client_idempotency_key`` is given).
- `list_session_salience_marks(repository: Any, *, desk_id: str | None=None, session_id: str | None=None, since: str | None=None, include_resolved: bool=False) -> list[dict[str, Any]]` ([source](../../../../../../src/learnloop/pads/salience.py), line 151) — List unprocessed ``salience`` marks for the current desk/session (no cross-session debt queue).
- `promote_salience_to_carried(repository: Any, *, annotation_id: str, text: str | None=None, carried_id: str | None=None, desk_id: str | None=None, clock: Any=None) -> dict[str, Any]` ([source](../../../../../../src/learnloop/pads/salience.py), line 249) — Promote a ``*`` salience mark into ``carried_questions`` (``[c] carry`` in Desk Drain).
- `promote_salience_to_pad(repository: Any, *, annotation_id: str, pad_id: str, block_id: str | None=None, position_key: str | None=None, client_id: str='workbench', clock: Any=None) -> dict[str, Any]` ([source](../../../../../../src/learnloop/pads/salience.py), line 291) — Lift a ``*`` salience mark's excerpt into a desk pad as an anchored ``source_quote`` (``[p] lift``).
- `dismiss_salience_mark(repository: Any, *, annotation_id: str, clock: Any=None) -> dict[str, Any]` ([source](../../../../../../src/learnloop/pads/salience.py), line 361) — Leave a ``*`` salience mark quiet (``[space] leave`` in Desk Drain); zero debt.

### Explicit exports

`__all__` declares:

- `dismiss_salience_mark`
- `drop_salience_mark`
- `list_session_salience_marks`
- `promote_salience_to_carried`
- `promote_salience_to_pad`

## Internal implementation anchors

- `_sha256(text: str) -> str` ([source](../../../../../../src/learnloop/pads/salience.py), line 23)
- `_next_position_key(connection: Any, pad_id: str) -> str` ([source](../../../../../../src/learnloop/pads/salience.py), line 27)
- `_lookup_span_quote(repository: Any, extraction_id: str, span_id: str, fallback_quote: str) -> tuple[str, str]` ([source](../../../../../../src/learnloop/pads/salience.py), line 32)
- `_load_salience_anchor(repository: Any, annotation_id: str) -> dict[str, Any]` ([source](../../../../../../src/learnloop/pads/salience.py), line 231)

## Who imports or calls it

> [!note] Static evidence boundary
> “Calls” below means a direct call through a statically imported name that the AST can resolve. Registry, entry-point, reflection, and string-based dispatch can add runtime consumers.

- [[Reference/Modules/learnloop_sidecar/handlers/pads_v3|learnloop_sidecar.handlers.pads_v3]] — imports `module`; statically calls `dismiss_salience_mark`, `drop_salience_mark`, `list_session_salience_marks`, `promote_salience_to_carried`, `promote_salience_to_pad`

## Dependencies

### LearnLoop dependencies

- [[Reference/Modules/learnloop/clock|learnloop.clock]] — imports `utc_now_iso`; calls `utc_now_iso`
- [[Reference/Modules/learnloop/db/stores/pad_reads|learnloop.db.stores.pad_reads]] — imports `module`; calls `head`, `heads`, `pad`
- [[Reference/Modules/learnloop/db/stores/pads|learnloop.db.stores.pads]] — imports `module`; calls `insert_anchor_event`, `insert_version`, `touch_pad`
- [[Reference/Modules/learnloop/desks/protocol|learnloop.desks.protocol]] — imports `OpRefused`; calls `OpRefused`
- [[Reference/Modules/learnloop/ids|learnloop.ids]] — imports `new_ulid`; calls `new_ulid`
- [[Reference/Modules/learnloop/pads/blocks|learnloop.pads.blocks]] — imports `key_between`; calls `key_between`
- [[Reference/Modules/learnloop/pads/carried|learnloop.pads.carried]] — imports `module`; calls `carry`

### Platform and third-party dependencies

- Standard library: `__future__`, `hashlib`, `json`, `typing`
- Third party: none imported directly

## Larger workflow participation

Use this module in context through:

- [[Initialize a Vault]]
- [[Start a Learning Cycle]]

Static participation evidence comes from [[Reference/Modules/learnloop_sidecar/handlers/pads_v3|learnloop_sidecar.handlers.pads_v3]].

The workflow notes own end-to-end sequencing; this reference owns only the module-level source map, contracts, and change surface.

## Tests that define behavior

- [tests/test_wb3_pads_craft.py](../../../../../../tests/test_wb3_pads_craft.py) — direct import
  - `test_salience_clicker_drop_list_and_promotions`

## Modification guidance

- Make changes here when the responsibility remains salience within learnloop.pads; otherwise move the behavior to its owning boundary.
- Run the directly importing tests below, then the architecture/import-linter checks when imports or public ownership change.
- Treat `__all__` as an intentional compatibility surface and update consumers and documentation when it changes.

### Regeneration and review checklist

1. Modify [src/learnloop/pads/salience.py](../../../../../../src/learnloop/pads/salience.py) and its owning tests.
2. Regenerate [[Module Catalog]] so imports, symbols, source provenance, and test anchors remain current.
3. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_validate.py`.
4. If ownership or workflow behavior changed, update the linked canonical concept or workflow note—not a duplicate explanation here.
