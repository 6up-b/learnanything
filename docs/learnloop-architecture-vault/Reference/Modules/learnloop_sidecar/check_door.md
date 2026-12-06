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

`learnloop_sidecar.check_door` exists within [[Reference/Modules/learnloop_sidecar/_package|learnloop_sidecar]] to own the behavior summarized by its module contract: The sidecar's door while an inline check is open and its answer can still be cold (``learnloop.intent.check_view``).

The authoritative system-level explanation remains in [[Architecture Overview]]; this note records where this source module participates rather than restating those concepts.

^module-purpose

## Source facts

| Fact | Value |
|---|---|
| Source | [src/learnloop_sidecar/check_door.py](../../../../../src/learnloop_sidecar/check_door.py) |
| Source lines | 256 |
| Owning package | [[Reference/Modules/learnloop_sidecar/_package|learnloop_sidecar]] |
| Architecture layer | `adapter` |
| Refactor status | `ACTIVE` |

## Public API

- `covered_for(vault: Any, repository: Any) -> Callable[[Any], Any]` ([source](../../../../../src/learnloop_sidecar/check_door.py), line 96) — The sections that treat the check's LOs (judged coverage, as the goal lens reads it), or None when coverage cannot be read (every reading is then held whole).
- `current_view(ctx: Any) -> Any` ([source](../../../../../src/learnloop_sidecar/check_door.py), line 117) — The check's view for this request (``check_view.NO_CHECK`` with no vault, no table or no open check).
- `closed(view: Any) -> SidecarError` ([source](../../../../../src/learnloop_sidecar/check_door.py), line 131)
- `door(name: str, handler: Callable[[Any, Any], Any]) -> Callable[[Any, Any], Any]` ([source](../../../../../src/learnloop_sidecar/check_door.py), line 136) — ``handler`` behind the check's door (module docstring).
- `veil_passages(view: Any, reply: Any, extraction_id: str | None=None) -> Any` ([source](../../../../../src/learnloop_sidecar/check_door.py), line 172) — ``reply`` with every passage the check's view hides replaced by its placeholder: a mapping naming a ``spanId`` and carrying words keeps its place and its ids, and sends no words, math or media.
- `veil_search(view: Any, reply: Any) -> Any` ([source](../../../../../src/learnloop_sidecar/check_door.py), line 189) — A search reply while the check is cold: in every group's ``rows``, a passage row as :func:`veil_passages` decides it, every other row (anything that is not a book's own passage) reduced to where it opens.
- `veil_granted(view: Any, reply: Any) -> Any` ([source](../../../../../src/learnloop_sidecar/check_door.py), line 211) — ``reply`` with every pad block the check's view does not show reduced to its place: it keeps its id, kind and position (no words, payload or provenance; an anchor drawn on it loses its stored JSON, which may quote what it was drawn on).
- `classes() -> dict[str, str]` ([source](../../../../../src/learnloop_sidecar/check_door.py), line 246) — Every registered method's class while a check is cold: ``open``, ``book``, ``granted`` or ``closed``.

### Module constants

- `CHECK_OPEN` ([src/learnloop_sidecar/check_door.py](../../../../../src/learnloop_sidecar/check_door.py), line 27)
- `CLOSED_MESSAGE` ([src/learnloop_sidecar/check_door.py](../../../../../src/learnloop_sidecar/check_door.py), line 28)
- `OPEN` ([src/learnloop_sidecar/check_door.py](../../../../../src/learnloop_sidecar/check_door.py), line 31)
- `BOOK` ([src/learnloop_sidecar/check_door.py](../../../../../src/learnloop_sidecar/check_door.py), line 71)
- `SEARCH_KEEP` ([src/learnloop_sidecar/check_door.py](../../../../../src/learnloop_sidecar/check_door.py), line 83)
- `GRANTED` ([src/learnloop_sidecar/check_door.py](../../../../../src/learnloop_sidecar/check_door.py), line 88)
- `PASSAGE_TEXT_KEYS` ([src/learnloop_sidecar/check_door.py](../../../../../src/learnloop_sidecar/check_door.py), line 93)
- `PASSAGE_LIST_KEYS` ([src/learnloop_sidecar/check_door.py](../../../../../src/learnloop_sidecar/check_door.py), line 94)

### Explicit exports

`__all__` declares:

- `BOOK`
- `CHECK_OPEN`
- `GRANTED`
- `OPEN`
- `classes`
- `closed`
- `covered_for`
- `current_view`
- `door`
- `veil_granted`
- `veil_passages`

## Internal implementation anchors

- `_blank_passage(node: Mapping[str, Any]) -> dict[str, Any]` ([source](../../../../../src/learnloop_sidecar/check_door.py), line 160)
- `_search_row(view: Any, row: Any) -> Any` ([source](../../../../../src/learnloop_sidecar/check_door.py), line 201)
- `_veil_granted(view: Any, reply: Any, hidden: set[str]) -> Any` ([source](../../../../../src/learnloop_sidecar/check_door.py), line 221)
- `_anchors_of(reply: Any, hidden: set[str]) -> Any` ([source](../../../../../src/learnloop_sidecar/check_door.py), line 236)

## Who imports or calls it

> [!note] Static evidence boundary
> “Calls” below means a direct call through a statically imported name that the AST can resolve. Registry, entry-point, reflection, and string-based dispatch can add runtime consumers.

- [[Reference/Modules/learnloop_sidecar/handlers/inline_checks|learnloop_sidecar.handlers.inline_checks]] — imports `module`; statically calls `covered_for`
- [[Reference/Modules/learnloop_sidecar/registry|learnloop_sidecar.registry]] — imports `door`; statically calls `door`

## Dependencies

### LearnLoop dependencies

- [[Reference/Modules/learnloop/intent/check_view|learnloop.intent.check_view]] — imports `module`; calls `open_administration`, `view`
- [[Reference/Modules/learnloop/source_retrieval/section_coverage|learnloop.source_retrieval.section_coverage]] — imports `module`; calls `Library`, `standing`
- [[Reference/Modules/learnloop_sidecar/errors|learnloop_sidecar.errors]] — imports `SidecarError`; calls `SidecarError`
- [[Reference/Modules/learnloop_sidecar/registry|learnloop_sidecar.registry]] — imports `METHOD_REGISTRY`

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
- [tests/test_check_open_door_census.py](../../../../../tests/test_check_open_door_census.py) — direct import
  - `test_an_open_methods_handler_reads_no_text_a_check_holds`
  - `test_every_method_but_the_open_ones_is_behind_the_door`
  - `test_every_method_is_in_exactly_one_class_and_every_listed_name_is_registered`
  - `test_while_a_check_is_cold_every_closed_method_is_refused_before_its_handler_runs`
  - `test_with_no_check_open_or_once_the_answer_is_practice_the_door_does_nothing`

## Modification guidance

- Change request/response adaptation or presentation here. Put reusable learning policy in its domain package, not in the adapter.
- Run the directly importing tests below, then the architecture/import-linter checks when imports or public ownership change.
- Treat `__all__` as an intentional compatibility surface and update consumers and documentation when it changes.

### Regeneration and review checklist

1. Modify [src/learnloop_sidecar/check_door.py](../../../../../src/learnloop_sidecar/check_door.py) and its owning tests.
2. Regenerate [[Module Catalog]] so imports, symbols, source provenance, and test anchors remain current.
3. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_validate.py`.
4. If ownership or workflow behavior changed, update the linked canonical concept or workflow note—not a duplicate explanation here.
