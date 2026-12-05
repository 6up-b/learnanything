---
title: "learnloop.daily_plan.adherence.waiting_room"
type: "module-reference"
status: "current"
refactor_status: "ACTIVE"
version: "1.0.0"
source_path: "src/learnloop/daily_plan/adherence/waiting_room.py"
source_paths:
  - "src/learnloop/daily_plan/adherence/waiting_room.py"
generated: true
generated_at: "2026-11-02"
package: "learnloop.daily_plan.adherence"
layer: "domain"
concepts:
  - "Architecture Overview"
workflows:
  - "Initialize a Vault"
  - "Start a Learning Cycle"
aliases:
  - "learnloop.daily_plan.adherence.waiting_room module"
  - "src/learnloop/daily_plan/adherence/waiting_room.py"
tags:
  - "docs/module"
  - "architecture/reference"
  - "refactor/active"
  - "layer/domain"
  - "package/learnloop-daily-plan-adherence"
---

# `learnloop.daily_plan.adherence.waiting_room`

> [!info] Generated source reference
> Facts in this note are generated from the Python AST and repository tests, at the commit in [[Reference/_generated|Generated Reference Provenance]]. Purpose and change guidance are conservative inferences from those facts. Regenerate with `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_generate.py`; do not hand-edit generated sections.

Up: [[Reference/Modules/learnloop/daily_plan/adherence/_package|learnloop.daily_plan.adherence]] · Root: [[Module Catalog]] · Jump to [[#Public API|API]], [[#Who imports or calls it|callers]], [[#Tests that define behavior|tests]], or [[#Modification guidance|change guidance]].

## Why this module exists

`learnloop.daily_plan.adherence.waiting_room` exists within [[Reference/Modules/learnloop/daily_plan/adherence/_package|learnloop.daily_plan.adherence]] to own the behavior summarized by its module contract: The phone's 2-minute waiting room (WB3 DA3): which of today's planned questions it offers, decided here.

The authoritative system-level explanation remains in [[Architecture Overview]]; this note records where this source module participates rather than restating those concepts.

^module-purpose

## Source facts

| Fact | Value |
|---|---|
| Source | [src/learnloop/daily_plan/adherence/waiting_room.py](../../../../../../../src/learnloop/daily_plan/adherence/waiting_room.py) |
| Source lines | 53 |
| Owning package | [[Reference/Modules/learnloop/daily_plan/adherence/_package|learnloop.daily_plan.adherence]] |
| Architecture layer | `domain` |
| Refactor status | `ACTIVE` |

## Public API

- `waiting_room_entries(planned: Iterable[Any], practice_items: Mapping[str, Any], titles: Mapping[str, str], deferred: Iterable[str]) -> list[dict[str, Any]]` ([source](../../../../../../../src/learnloop/daily_plan/adherence/waiting_room.py), line 30) — Today's open planned questions the waiting room may offer, in plan order: unresolved, not displaced, not put off, at most :data:`MAX_WAITING_ROOM_SECONDS`, and of a micro-drill kind.

### Module constants

- `MAX_WAITING_ROOM_SECONDS` ([src/learnloop/daily_plan/adherence/waiting_room.py](../../../../../../../src/learnloop/daily_plan/adherence/waiting_room.py), line 16)
- `KIND_BY_MODE` ([src/learnloop/daily_plan/adherence/waiting_room.py](../../../../../../../src/learnloop/daily_plan/adherence/waiting_room.py), line 19)

### Explicit exports

`__all__` declares:

- `KIND_BY_MODE`
- `MAX_WAITING_ROOM_SECONDS`
- `waiting_room_entries`

## Internal implementation anchors

No private top-level function or class definition is declared in this file.

## Who imports or calls it

> [!note] Static evidence boundary
> “Calls” below means a direct call through a statically imported name that the AST can resolve. Registry, entry-point, reflection, and string-based dispatch can add runtime consumers.

- [[Reference/Modules/learnloop_sidecar/handlers/adherence|learnloop_sidecar.handlers.adherence]] — imports `waiting_room_entries`; statically calls `waiting_room_entries`

## Dependencies

### LearnLoop dependencies

No internal Python dependency was found by static analysis.

### Platform and third-party dependencies

- Standard library: `__future__`, `collections`, `typing`
- Third party: none imported directly

## Larger workflow participation

Use this module in context through:

- [[Initialize a Vault]]
- [[Start a Learning Cycle]]

Static participation evidence comes from [[Reference/Modules/learnloop_sidecar/handlers/adherence|learnloop_sidecar.handlers.adherence]].

The workflow notes own end-to-end sequencing; this reference owns only the module-level source map, contracts, and change surface.

## Tests that define behavior

- [tests/test_waiting_room_offers_planned_drills_without_stems.py](../../../../../../../tests/test_waiting_room_offers_planned_drills_without_stems.py) — direct import
  - `test_no_mode_defaults_to_a_setup_only_drill`

## Modification guidance

- Make changes here when the responsibility remains waiting room within learnloop.daily_plan.adherence; otherwise move the behavior to its owning boundary.
- Run the directly importing tests below, then the architecture/import-linter checks when imports or public ownership change.
- Treat `__all__` as an intentional compatibility surface and update consumers and documentation when it changes.

### Regeneration and review checklist

1. Modify [src/learnloop/daily_plan/adherence/waiting_room.py](../../../../../../../src/learnloop/daily_plan/adherence/waiting_room.py) and its owning tests.
2. Regenerate [[Module Catalog]] so imports, symbols, source provenance, and test anchors remain current.
3. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_validate.py`.
4. If ownership or workflow behavior changed, update the linked canonical concept or workflow note—not a duplicate explanation here.
