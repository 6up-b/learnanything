---
title: "learnloop.pads.lenses"
type: "module-reference"
status: "current"
refactor_status: "ACTIVE"
version: "1.0.0"
source_path: "src/learnloop/pads/lenses.py"
source_paths:
  - "src/learnloop/pads/lenses.py"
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
  - "learnloop.pads.lenses module"
  - "src/learnloop/pads/lenses.py"
tags:
  - "docs/module"
  - "architecture/reference"
  - "refactor/active"
  - "layer/domain"
  - "package/learnloop-pads"
---

# `learnloop.pads.lenses`

> [!info] Generated source reference
> Facts in this note are generated from the Python AST and repository tests, at the commit in [[Reference/_generated|Generated Reference Provenance]]. Purpose and change guidance are conservative inferences from those facts. Regenerate with `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_generate.py`; do not hand-edit generated sections.

Up: [[Reference/Modules/learnloop/pads/_package|learnloop.pads]] · Root: [[Module Catalog]] · Jump to [[#Public API|API]], [[#Who imports or calls it|callers]], [[#Tests that define behavior|tests]], or [[#Modification guidance|change guidance]].

## Why this module exists

`learnloop.pads.lenses` exists within [[Reference/Modules/learnloop/pads/_package|learnloop.pads]] to own the behavior summarized by its module contract: Thinking Move ``/lens`` journeys & *ThinkFlow* pattern extractor (WB3 WC6, spec §4.6).

The authoritative system-level explanation remains in [[Architecture Overview]]; this note records where this source module participates rather than restating those concepts.

^module-purpose

## Source facts

| Fact | Value |
|---|---|
| Source | [src/learnloop/pads/lenses.py](../../../../../../src/learnloop/pads/lenses.py) |
| Source lines | 321 |
| Owning package | [[Reference/Modules/learnloop/pads/_package|learnloop.pads]] |
| Architecture layer | `domain` |
| Refactor status | `ACTIVE` |

## Public API

- `normalize_slug(raw: str) -> str` ([source](../../../../../../src/learnloop/pads/lenses.py), line 88)
- `list_lenses(repository: Any, *, include_archived: bool=False) -> list[dict[str, Any]]` ([source](../../../../../../src/learnloop/pads/lenses.py), line 109) — Return built-in lenses merged with persisted ``pad_lenses`` rows.
- `save_lens(repository: Any, *, slug: str, title: str, stages: list[Mapping[str, Any]], origin: str='learner', lens_id: str | None=None, clock: Any=None) -> dict[str, Any]` ([source](../../../../../../src/learnloop/pads/lenses.py), line 127) — Create or update a personal / extracted lens in ``pad_lenses``.
- `detect_repeated_patterns(repository: Any, *, min_pads: int=3, min_length: int=3, max_length: int=6) -> list[dict[str, Any]]` ([source](../../../../../../src/learnloop/pads/lenses.py), line 213) — Zero-LLM *ThinkFlow* detector: find repeated contiguous 3+ heading/stage sequences across >= ``min_pads`` pads.

### Module constants

- `BUILTIN_LENSES` ([src/learnloop/pads/lenses.py](../../../../../../src/learnloop/pads/lenses.py), line 20)
- `_SLUG_RE` ([src/learnloop/pads/lenses.py](../../../../../../src/learnloop/pads/lenses.py), line 81)
- `_HEADING_RE` ([src/learnloop/pads/lenses.py](../../../../../../src/learnloop/pads/lenses.py), line 82)
- `_BOLD_PREFIX_RE` ([src/learnloop/pads/lenses.py](../../../../../../src/learnloop/pads/lenses.py), line 83)
- `_COLON_PREFIX_RE` ([src/learnloop/pads/lenses.py](../../../../../../src/learnloop/pads/lenses.py), line 84)
- `_NUM_PREFIX_RE` ([src/learnloop/pads/lenses.py](../../../../../../src/learnloop/pads/lenses.py), line 85)

### Explicit exports

`__all__` declares:

- `BUILTIN_LENSES`
- `detect_repeated_patterns`
- `list_lenses`
- `normalize_slug`
- `save_lens`

## Internal implementation anchors

- `_row_to_lens(row: Sequence[Any]) -> dict[str, Any]` ([source](../../../../../../src/learnloop/pads/lenses.py), line 97)
- `_extract_block_label(head: Mapping[str, Any]) -> tuple[str, str] | None` ([source](../../../../../../src/learnloop/pads/lenses.py), line 189) — Extract a normalized structural label ``(canonical_key, display_label)`` from one block.

## Who imports or calls it

> [!note] Static evidence boundary
> “Calls” below means a direct call through a statically imported name that the AST can resolve. Registry, entry-point, reflection, and string-based dispatch can add runtime consumers.

- [[Reference/Modules/learnloop_sidecar/handlers/pads_v3|learnloop_sidecar.handlers.pads_v3]] — imports `module`; statically calls `detect_repeated_patterns`, `list_lenses`, `save_lens`

## Dependencies

### LearnLoop dependencies

- [[Reference/Modules/learnloop/clock|learnloop.clock]] — imports `utc_now_iso`; calls `utc_now_iso`
- [[Reference/Modules/learnloop/db/stores/pad_reads|learnloop.db.stores.pad_reads]] — imports `module`; calls `heads`
- [[Reference/Modules/learnloop/desks/protocol|learnloop.desks.protocol]] — imports `OpRefused`; calls `OpRefused`
- [[Reference/Modules/learnloop/ids|learnloop.ids]] — imports `new_ulid`; calls `new_ulid`

### Platform and third-party dependencies

- Standard library: `__future__`, `collections`, `json`, `re`, `typing`
- Third party: none imported directly

## Larger workflow participation

Use this module in context through:

- [[Initialize a Vault]]
- [[Start a Learning Cycle]]

Static participation evidence comes from [[Reference/Modules/learnloop_sidecar/handlers/pads_v3|learnloop_sidecar.handlers.pads_v3]].

The workflow notes own end-to-end sequencing; this reference owns only the module-level source map, contracts, and change surface.

## Tests that define behavior

- [tests/test_wb3_pads_craft.py](../../../../../../tests/test_wb3_pads_craft.py) — direct import
  - `test_lenses_and_thinkflow_pattern_detection`

## Modification guidance

- Make changes here when the responsibility remains lenses within learnloop.pads; otherwise move the behavior to its owning boundary.
- Run the directly importing tests below, then the architecture/import-linter checks when imports or public ownership change.
- Treat `__all__` as an intentional compatibility surface and update consumers and documentation when it changes.

### Regeneration and review checklist

1. Modify [src/learnloop/pads/lenses.py](../../../../../../src/learnloop/pads/lenses.py) and its owning tests.
2. Regenerate [[Module Catalog]] so imports, symbols, source provenance, and test anchors remain current.
3. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_validate.py`.
4. If ownership or workflow behavior changed, update the linked canonical concept or workflow note—not a duplicate explanation here.
