---
title: "learnloop.db.stores.legacy_captures"
type: "module-reference"
status: "current"
refactor_status: "ACTIVE"
version: "1.0.0"
source_path: "src/learnloop/db/stores/legacy_captures.py"
source_paths:
  - "src/learnloop/db/stores/legacy_captures.py"
generated: true
generated_at: "2026-11-02"
package: "learnloop.db.stores"
layer: "infrastructure"
concepts:
  - "State and Persistence"
  - "Architecture Overview"
workflows:
  - "Inspect Persistent State"
  - "Doctor Migrations and Recovery"
aliases:
  - "learnloop.db.stores.legacy_captures module"
  - "src/learnloop/db/stores/legacy_captures.py"
tags:
  - "docs/module"
  - "architecture/reference"
  - "refactor/active"
  - "layer/infrastructure"
  - "package/learnloop-db-stores"
---

# `learnloop.db.stores.legacy_captures`

> [!info] Generated source reference
> Facts in this note are generated from the Python AST and repository tests, at the commit in [[Reference/_generated|Generated Reference Provenance]]. Purpose and change guidance are conservative inferences from those facts. Regenerate with `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_generate.py`; do not hand-edit generated sections.

Up: [[Reference/Modules/learnloop/db/stores/_package|learnloop.db.stores]] · Root: [[Module Catalog]] · Jump to [[#Public API|API]], [[#Who imports or calls it|callers]], [[#Tests that define behavior|tests]], or [[#Modification guidance|change guidance]].

## Why this module exists

`learnloop.db.stores.legacy_captures` exists within [[Reference/Modules/learnloop/db/stores/_package|learnloop.db.stores]] to own the behavior summarized by its module contract: Historical text writes, frozen once by the capture tag's activation (and by nothing else).

The authoritative system-level explanation remains in [[State and Persistence]], [[Architecture Overview]]; this note records where this source module participates rather than restating those concepts.

^module-purpose

## Source facts

| Fact | Value |
|---|---|
| Source | [src/learnloop/db/stores/legacy_captures.py](../../../../../../../src/learnloop/db/stores/legacy_captures.py) |
| Source lines | 318 |
| Owning package | [[Reference/Modules/learnloop/db/stores/_package|learnloop.db.stores]] |
| Architecture layer | `infrastructure` |
| Refactor status | `ACTIVE` |

## Public API

- `reconstruct_legacy(connection: Any, *, algorithm_version: str, recorded_at: str, titles: Mapping[str, str] | None=None) -> int` ([source](../../../../../../../src/learnloop/db/stores/legacy_captures.py), line 270) — Activation only: freeze every historical text write once, certified or labelled (module doc), and record the attempts no context-bearing write names as an inventory.

### Module constants

- `MODEL_WRITES` ([src/learnloop/db/stores/legacy_captures.py](../../../../../../../src/learnloop/db/stores/legacy_captures.py), line 36)
- `UNKNOWN_NAMES` ([src/learnloop/db/stores/legacy_captures.py](../../../../../../../src/learnloop/db/stores/legacy_captures.py), line 41)
- `UNKNOWN_REVISIONS` ([src/learnloop/db/stores/legacy_captures.py](../../../../../../../src/learnloop/db/stores/legacy_captures.py), line 42)
- `_QUOTED` ([src/learnloop/db/stores/legacy_captures.py](../../../../../../../src/learnloop/db/stores/legacy_captures.py), line 43)
- `_BULLET` ([src/learnloop/db/stores/legacy_captures.py](../../../../../../../src/learnloop/db/stores/legacy_captures.py), line 44)

## Internal implementation anchors

- `class _Verdict` ([source](../../../../../../../src/learnloop/db/stores/legacy_captures.py), line 48)
- `_shown_segments(prompt: str) -> set[str]` ([source](../../../../../../../src/learnloop/db/stores/legacy_captures.py), line 54) — Hashes of the spans a prompt can show a name as: a line, what follows a label, a quoted span.
- `_string_leaves(value: Any)` ([source](../../../../../../../src/learnloop/db/stores/legacy_captures.py), line 71)
- `class _Certifier` ([source](../../../../../../../src/learnloop/db/stores/legacy_captures.py), line 82)
- `_payload_state(connection: Any, verdict: _Verdict) -> dict[str, Any]` ([source](../../../../../../../src/learnloop/db/stores/legacy_captures.py), line 258) — The request a certified write was sent, when exactly one retained prompt is its (EP2's ``exact``); else ``missing``: no historical request is rebuilt from today's content.

## Who imports or calls it

> [!note] Static evidence boundary
> “Calls” below means a direct call through a statically imported name that the AST can resolve. Registry, entry-point, reflection, and string-based dispatch can add runtime consumers.

- [[Reference/Modules/learnloop/ops/upgrades|learnloop.ops.upgrades]] — imports `reconstruct_legacy`; statically calls `reconstruct_legacy`

## Dependencies

### LearnLoop dependencies

- [[Reference/Modules/learnloop/db/stores/input_captures|learnloop.db.stores.input_captures]] — imports `Capture`, `REFERENCE_VERSION`, `canonical`, `digest`, `insert`, `legacy_for_write`, `resolve_references`; calls `canonical`, `digest`, `insert`, `legacy_for_write`, `resolve_references`
- [[Reference/Modules/learnloop/db/stores/write_provenance|learnloop.db.stores.write_provenance]] — imports `WriteRecord`, `_decode`; calls `_decode`

### Platform and third-party dependencies

- Standard library: `__future__`, `collections`, `dataclasses`, `json`, `re`, `typing`
- Third party: none imported directly

## Larger workflow participation

Use this module in context through:

- [[Inspect Persistent State]]
- [[Doctor Migrations and Recovery]]

Static participation evidence comes from [[Reference/Modules/learnloop/ops/upgrades|learnloop.ops.upgrades]].

The workflow notes own end-to-end sequencing; this reference owns only the module-level source map, contracts, and change surface.

## Tests that define behavior

- [tests/test_capture_tag_activation.py](../../../../../../../tests/test_capture_tag_activation.py) — direct import
  - `test_live_history_is_certified_from_its_retained_prompt_once_and_released_at_the_tag`
- [tests/test_input_capture_store.py](../../../../../../../tests/test_input_capture_store.py) — direct import
  - `test_legacy_reconstruction_preserves_evidence_and_every_union_contribution`
- [tests/test_legacy_capture_certification.py](../../../../../../../tests/test_legacy_capture_certification.py) — direct import

## Modification guidance

- Change persistence mechanics or the owning table-family API here. Schema changes must include a migration, an explicit table role, and rebuild/compatibility review.
- Run the directly importing tests below, then the architecture/import-linter checks when imports or public ownership change.

### Regeneration and review checklist

1. Modify [src/learnloop/db/stores/legacy_captures.py](../../../../../../../src/learnloop/db/stores/legacy_captures.py) and its owning tests.
2. Regenerate [[Module Catalog]] so imports, symbols, source provenance, and test anchors remain current.
3. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_validate.py`.
4. If ownership or workflow behavior changed, update the linked canonical concept or workflow note—not a duplicate explanation here.
