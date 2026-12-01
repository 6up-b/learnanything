---
title: "learnloop.teacher.delayed_draw"
type: "module-reference"
status: "current"
refactor_status: "ACTIVE"
version: "1.0.0"
source_path: "src/learnloop/teacher/delayed_draw.py"
source_paths:
  - "src/learnloop/teacher/delayed_draw.py"
generated: true
generated_at: "2026-11-02"
package: "learnloop.teacher"
layer: "domain"
concepts:
  - "Architecture Overview"
workflows:
  - "Initialize a Vault"
  - "Start a Learning Cycle"
aliases:
  - "learnloop.teacher.delayed_draw module"
  - "src/learnloop/teacher/delayed_draw.py"
tags:
  - "docs/module"
  - "architecture/reference"
  - "refactor/active"
  - "layer/domain"
  - "package/learnloop-teacher"
---

# `learnloop.teacher.delayed_draw`

> [!info] Generated source reference
> Facts in this note are generated from the Python AST and repository tests, at the commit in [[Reference/_generated|Generated Reference Provenance]]. Purpose and change guidance are conservative inferences from those facts. Regenerate with `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_generate.py`; do not hand-edit generated sections.

Up: [[Reference/Modules/learnloop/teacher/_package|learnloop.teacher]] · Root: [[Module Catalog]] · Jump to [[#Public API|API]], [[#Who imports or calls it|callers]], [[#Tests that define behavior|tests]], or [[#Modification guidance|change guidance]].

## Why this module exists

`learnloop.teacher.delayed_draw` exists within [[Reference/Modules/learnloop/teacher/_package|learnloop.teacher]] to own the behavior summarized by its module contract: Teacher TE6's vault-or-generated draw for a landed node's retention check (spec_teacher_v2 §7.2; owner Q2).

The authoritative system-level explanation remains in [[Architecture Overview]]; this note records where this source module participates rather than restating those concepts.

^module-purpose

## Source facts

| Fact | Value |
|---|---|
| Source | [src/learnloop/teacher/delayed_draw.py](../../../../../../src/learnloop/teacher/delayed_draw.py) |
| Source lines | 51 |
| Owning package | [[Reference/Modules/learnloop/teacher/_package|learnloop.teacher]] |
| Architecture layer | `domain` |
| Refactor status | `ACTIVE` |

## Public API

- `seed_for(lesson_id: str, node_id: str) -> str` ([source](../../../../../../src/learnloop/teacher/delayed_draw.py), line 30) — The draw's seed: a function of the lesson and the node alone (both persisted ids), recorded on the commitment.
- `source_draw(lesson_id: str, node_id: str, *, vault_item_id: str | None) -> dict[str, Any]` ([source](../../../../../../src/learnloop/teacher/delayed_draw.py), line 36) — The node's check source and what was decided: with no vault candidate, generated with propensity 1; otherwise a uniform from a seed naming the lesson and the node (never the candidates, so the forecast at landing and the close agree), vault below :data:`VAULT_SHARE`.

### Module constants

- `DRAW_VERSION` ([src/learnloop/teacher/delayed_draw.py](../../../../../../src/learnloop/teacher/delayed_draw.py), line 17)
- `VAULT_SHARE` ([src/learnloop/teacher/delayed_draw.py](../../../../../../src/learnloop/teacher/delayed_draw.py), line 19)

### Explicit exports

`__all__` declares:

- `DRAW_VERSION`
- `GENERATED`
- `VAULT`
- `VAULT_SHARE`
- `seed_for`
- `source_draw`

## Internal implementation anchors

- `_uniform(seed: str) -> float` ([source](../../../../../../src/learnloop/teacher/delayed_draw.py), line 23) — A uniform in [0, 1) from the seed (53 bits of a SHA-256, as the delayed picker's tie draws).

## Who imports or calls it

> [!note] Static evidence boundary
> “Calls” below means a direct call through a statically imported name that the AST can resolve. Registry, entry-point, reflection, and string-based dispatch can add runtime consumers.

- [[Reference/Modules/learnloop/teacher/checks|learnloop.teacher.checks]] — imports `GENERATED`, `source_draw`; statically calls `source_draw`
- [[Reference/Modules/learnloop/teacher/delayed_generated|learnloop.teacher.delayed_generated]] — imports `DRAW_VERSION`, `VAULT_SHARE`, `source_draw`

## Dependencies

### LearnLoop dependencies

No internal Python dependency was found by static analysis.

### Platform and third-party dependencies

- Standard library: `__future__`, `hashlib`, `typing`
- Third party: none imported directly

## Larger workflow participation

Use this module in context through:

- [[Initialize a Vault]]
- [[Start a Learning Cycle]]

Static participation evidence comes from [[Reference/Modules/learnloop/teacher/checks|learnloop.teacher.checks]], [[Reference/Modules/learnloop/teacher/delayed_generated|learnloop.teacher.delayed_generated]].

The workflow notes own end-to-end sequencing; this reference owns only the module-level source map, contracts, and change surface.

## Tests that define behavior

- [tests/teacher_te6_helpers.py](../../../../../../tests/teacher_te6_helpers.py) — direct import

## Modification guidance

- Make changes here when the responsibility remains delayed draw within learnloop.teacher; otherwise move the behavior to its owning boundary.
- Run the directly importing tests below, then the architecture/import-linter checks when imports or public ownership change.
- Treat `__all__` as an intentional compatibility surface and update consumers and documentation when it changes.

### Regeneration and review checklist

1. Modify [src/learnloop/teacher/delayed_draw.py](../../../../../../src/learnloop/teacher/delayed_draw.py) and its owning tests.
2. Regenerate [[Module Catalog]] so imports, symbols, source provenance, and test anchors remain current.
3. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_validate.py`.
4. If ownership or workflow behavior changed, update the linked canonical concept or workflow note—not a duplicate explanation here.
