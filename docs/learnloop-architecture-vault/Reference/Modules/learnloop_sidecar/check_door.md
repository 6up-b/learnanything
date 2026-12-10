---
title: "learnloop_sidecar.check_door"
type: "module-reference"
status: "current"
refactor_status: "ACTIVE"
version: "1.0.0"
source_path: "src/learnloop_sidecar/check_door.py"
source_paths:
  - "src/learnloop_sidecar/check_door.py"
generated: true
generated_at: "2026-11-02"
package: "learnloop_sidecar"
layer: "adapter"
concepts:
  - "Architecture Overview"
workflows:
  - "Initialize a Vault"
  - "Start a Learning Cycle"
  - "Import Canonical Sources"
  - "Process Model Output"
  - "Inspect Persistent State"
aliases:
  - "learnloop_sidecar.check_door module"
  - "src/learnloop_sidecar/check_door.py"
tags:
  - "docs/module"
  - "architecture/reference"
  - "refactor/active"
  - "layer/adapter"
  - "package/learnloop-sidecar"
---

# `learnloop_sidecar.check_door`

> [!info] Generated source reference
> Facts in this note are generated from the Python AST and repository tests, at the commit in [[Reference/_generated|Generated Reference Provenance]]. Purpose and change guidance are conservative inferences from those facts. Regenerate with `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_generate.py`; do not hand-edit generated sections.

Up: [[Reference/Modules/learnloop_sidecar/_package|learnloop_sidecar]] · Root: [[Module Catalog]] · Jump to [[#Public API|API]], [[#Who imports or calls it|callers]], [[#Tests that define behavior|tests]], or [[#Modification guidance|change guidance]].

## Why this module exists

`learnloop_sidecar.check_door` exists within [[Reference/Modules/learnloop_sidecar/_package|learnloop_sidecar]] to own the behavior summarized by its module contract: The desktop's door while an inline check is open on it and its answer can still be cold (``learnloop.intent.check_view``).

The authoritative system-level explanation remains in [[Architecture Overview]]; this note records where this source module participates rather than restating those concepts.

^module-purpose

## Source facts

| Fact | Value |
|---|---|
| Source | [src/learnloop_sidecar/check_door.py](../../../../../src/learnloop_sidecar/check_door.py) |
| Source lines | 365 |
| Owning package | [[Reference/Modules/learnloop_sidecar/_package|learnloop_sidecar]] |
| Architecture layer | `adapter` |
| Refactor status | `ACTIVE` |

## Public API

- `covered_for(vault: Any, repository: Any) -> Callable[[Any], Any]` ([source](../../../../../src/learnloop_sidecar/check_door.py), line 79) — The sections that treat the check's LOs (judged coverage, as the goal lens reads it), or None when coverage cannot be read (every reading is then held whole).
- `owning(ctx: Any) -> bool` ([source](../../../../../src/learnloop_sidecar/check_door.py), line 100) — Whether this request comes from the device that owns an inline administration: the desktop sidecar, the only host the check's RPCs are open to (a remote origin is the phone host or another device).
- `current_view(ctx: Any) -> Any` ([source](../../../../../src/learnloop_sidecar/check_door.py), line 107) — The check's view for this request (``check_view.NO_CHECK`` off the owning device, with no vault, no table or no open check).
- `closed(view: Any) -> SidecarError` ([source](../../../../../src/learnloop_sidecar/check_door.py), line 128)
- `door(name: str, handler: Callable[[Any, Any], Any]) -> Callable[[Any, Any], Any]` ([source](../../../../../src/learnloop_sidecar/check_door.py), line 133) — ``handler`` behind the check's door (module docstring).
- `veil_passages(view: Any, reply: Any, extraction_id: str | None=None) -> Any` ([source](../../../../../src/learnloop_sidecar/check_door.py), line 174) — ``reply`` with every passage the check's view hides replaced by its placeholder: a mapping naming a ``spanId`` and carrying words keeps its place and its ids, and sends no words, math or media.
- `veil_search(view: Any, reply: Any, repository: Any=None) -> Any` ([source](../../../../../src/learnloop_sidecar/check_door.py), line 191) — A search reply while the check is cold: a book's row as sent, a passage row as :func:`veil_passages` decides it, and a row of the learner's own (a note, a gap, a pad block, a thread, an exchange, a lesson) with its words empty unless an opening measured exactly them.
- `veil_granted(view: Any, reply: Any, repository: Any=None) -> Any` ([source](../../../../../src/learnloop_sidecar/check_door.py), line 249) — ``reply`` with every pad block the check's view does not show reduced to its place: it keeps its id, kind and position (no words, payload or provenance; an anchor drawn on it loses its stored JSON, which may quote what it was drawn on).
- `veil_compare(view: Any, reply: Any) -> Any` ([source](../../../../../src/learnloop_sidecar/check_door.py), line 321) — ``reply`` with every comparison table's payload veiled for the passages the check's view holds (the table's own rule, ``compare_table.veil_compare_table_for_check``, given the held passages its cells name).

### Module constants

- `CHECK_OPEN` ([src/learnloop_sidecar/check_door.py](../../../../../src/learnloop_sidecar/check_door.py), line 36)
- `CLOSED_MESSAGE` ([src/learnloop_sidecar/check_door.py](../../../../../src/learnloop_sidecar/check_door.py), line 37)
- `CLOSED` ([src/learnloop_sidecar/check_door.py](../../../../../src/learnloop_sidecar/check_door.py), line 40)
- `COMPARE` ([src/learnloop_sidecar/check_door.py](../../../../../src/learnloop_sidecar/check_door.py), line 43)
- `BOOK` ([src/learnloop_sidecar/check_door.py](../../../../../src/learnloop_sidecar/check_door.py), line 51)
- `BOOK_GROUPS` ([src/learnloop_sidecar/check_door.py](../../../../../src/learnloop_sidecar/check_door.py), line 65)
- `ROW_STRUCTURE` ([src/learnloop_sidecar/check_door.py](../../../../../src/learnloop_sidecar/check_door.py), line 68)
- `GRANTED` ([src/learnloop_sidecar/check_door.py](../../../../../src/learnloop_sidecar/check_door.py), line 71)
- `PASSAGE_TEXT_KEYS` ([src/learnloop_sidecar/check_door.py](../../../../../src/learnloop_sidecar/check_door.py), line 76)
- `PASSAGE_LIST_KEYS` ([src/learnloop_sidecar/check_door.py](../../../../../src/learnloop_sidecar/check_door.py), line 77)

### Explicit exports

`__all__` declares:

- `BOOK`
- `CHECK_OPEN`
- `CLOSED`
- `COMPARE`
- `GRANTED`
- `OPEN`
- `closed`
- `covered_for`
- `current_view`
- `door`
- `owning`
- `veil_compare`
- `veil_granted`
- `veil_passages`
- `veil_search`

## Internal implementation anchors

- `_blank_passage(node: Mapping[str, Any]) -> dict[str, Any]` ([source](../../../../../src/learnloop_sidecar/check_door.py), line 162)
- `_search_row(view: Any, row: Any, repository: Any, group: str) -> Any` ([source](../../../../../src/learnloop_sidecar/check_door.py), line 207)
- `_structural(key: str) -> bool` ([source](../../../../../src/learnloop_sidecar/check_door.py), line 218)
- `_granted_row(view: Any, row: Mapping[str, Any], repository: Any) -> bool` ([source](../../../../../src/learnloop_sidecar/check_door.py), line 222) — A learner's row whose words an opening measured: its pad block's current body or its exchange's question and answer, compared by digest with the grant.
- `_bodies(reply: Any) -> list[str]` ([source](../../../../../src/learnloop_sidecar/check_door.py), line 263)
- `_provenances(repository: Any, reply: Any) -> dict[str, str]` ([source](../../../../../src/learnloop_sidecar/check_door.py), line 273) — Who wrote each version whose words a ``pad.get`` reply sends (``pad_block_versions.provenance``, by version id; a synced copy's is its canonical block's head).
- `_body_version(block: Mapping[str, Any]) -> str` ([source](../../../../../src/learnloop_sidecar/check_door.py), line 287) — The version whose words a ``pad.get`` block sends: a synced copy sends its canonical block's head (``pad_view`` substitutes them), so it is judged by that version's writer, as the canonical block itself is.
- `_head_versions(reply: Any) -> list[str]` ([source](../../../../../src/learnloop_sidecar/check_door.py), line 295)
- `_veil_granted(view: Any, reply: Any, hidden: set[str], earlier: set[str], provenances: Mapping[str, str]) -> Any` ([source](../../../../../src/learnloop_sidecar/check_door.py), line 305)
- `_places(payload: Mapping[str, Any]) -> set[tuple[str, str]]` ([source](../../../../../src/learnloop_sidecar/check_door.py), line 337) — Every (reading, passage) a table's source cells quote: a cell's own reading, else its column's (a table's payload is sent as stored, with snake_case keys).
- `_anchors_of(reply: Any, hidden: set[str]) -> Any` ([source](../../../../../src/learnloop_sidecar/check_door.py), line 354)

## Who imports or calls it

> [!note] Static evidence boundary
> “Calls” below means a direct call through a statically imported name that the AST can resolve. Registry, entry-point, reflection, and string-based dispatch can add runtime consumers.

- [[Reference/Modules/learnloop_sidecar/handlers/inline_checks|learnloop_sidecar.handlers.inline_checks]] — imports `module`; statically calls `covered_for`
- [[Reference/Modules/learnloop_sidecar/registry|learnloop_sidecar.registry]] — imports `door`; statically calls `door`

## Dependencies

### LearnLoop dependencies

- [[Reference/Modules/learnloop/db/stores/pad_reads|learnloop.db.stores.pad_reads]] — imports `module`; calls `head`
- [[Reference/Modules/learnloop/intent/check_view|learnloop.intent.check_view]] — imports `digest`, `earlier_bodies`, `exchange_text`, `module`; calls `digest`, `earlier_bodies`, `exchange_text`, `open_administration`, `view`
- [[Reference/Modules/learnloop/intent/inline_administration|learnloop.intent.inline_administration]] — imports `host_places`, `mark_released`; calls `mark_released`
- [[Reference/Modules/learnloop/pads/compare_table|learnloop.pads.compare_table]] — imports `veil_compare_table_for_check`; calls `veil_compare_table_for_check`
- [[Reference/Modules/learnloop/source_retrieval/section_coverage|learnloop.source_retrieval.section_coverage]] — imports `module`; calls `Library`, `standing`
- [[Reference/Modules/learnloop_sidecar/check_door_open|learnloop_sidecar.check_door_open]] — imports `OPEN`
- [[Reference/Modules/learnloop_sidecar/errors|learnloop_sidecar.errors]] — imports `SidecarError`; calls `SidecarError`

### Platform and third-party dependencies

- Standard library: `__future__`, `collections`, `functools`, `typing`
- Third party: none imported directly

## Larger workflow participation

Use this module in context through:

- [[Initialize a Vault]]
- [[Start a Learning Cycle]]
- [[Import Canonical Sources]]
- [[Process Model Output]]
- [[Inspect Persistent State]]

Static participation evidence comes from [[Reference/Modules/learnloop_sidecar/handlers/inline_checks|learnloop_sidecar.handlers.inline_checks]], [[Reference/Modules/learnloop_sidecar/registry|learnloop_sidecar.registry]].

The workflow notes own end-to-end sequencing; this reference owns only the module-level source map, contracts, and change surface.

## Tests that define behavior

- [tests/check_door_helpers.py](../../../../../tests/check_door_helpers.py) — direct import
- [tests/test_check_door_scope.py](../../../../../tests/test_check_door_scope.py) — direct import
  - `test_another_origin_reads_as_before_while_a_desktop_check_is_cold_even_with_the_desktop_gone`
- [tests/test_check_open_door_census.py](../../../../../tests/test_check_open_door_census.py) — direct import
  - `test_each_content_read_is_behind_the_door_and_an_unclassified_method_answers_as_always`
  - `test_every_registered_method_is_in_exactly_one_explicit_class`
  - `test_what_must_stay_usable_while_a_check_is_cold_is_open`
  - `test_while_a_check_is_cold_a_closed_methods_handler_never_runs`
  - `test_with_no_check_open_or_once_released_the_door_does_nothing`

## Modification guidance

- Change request/response adaptation or presentation here. Put reusable learning policy in its domain package, not in the adapter.
- Run the directly importing tests below, then the architecture/import-linter checks when imports or public ownership change.
- Treat `__all__` as an intentional compatibility surface and update consumers and documentation when it changes.

### Regeneration and review checklist

1. Modify [src/learnloop_sidecar/check_door.py](../../../../../src/learnloop_sidecar/check_door.py) and its owning tests.
2. Regenerate [[Module Catalog]] so imports, symbols, source provenance, and test anchors remain current.
3. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_validate.py`.
4. If ownership or workflow behavior changed, update the linked canonical concept or workflow note—not a duplicate explanation here.
