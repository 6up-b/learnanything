---
title: "learnloop.field.claim_attempts"
type: "module-reference"
status: "current"
refactor_status: "ACTIVE"
version: "1.0.0"
source_path: "src/learnloop/field/claim_attempts.py"
source_paths:
  - "src/learnloop/field/claim_attempts.py"
generated: true
generated_at: "2026-11-02"
package: "learnloop.field"
layer: "domain"
concepts:
  - "Architecture Overview"
workflows:
  - "Process Model Output"
  - "Inspect Persistent State"
aliases:
  - "learnloop.field.claim_attempts module"
  - "src/learnloop/field/claim_attempts.py"
tags:
  - "docs/module"
  - "architecture/reference"
  - "refactor/active"
  - "layer/domain"
  - "package/learnloop-field"
---

# `learnloop.field.claim_attempts`

> [!info] Generated source reference
> Facts in this note are generated from the Python AST and repository tests, at the commit in [[Reference/_generated|Generated Reference Provenance]]. Purpose and change guidance are conservative inferences from those facts. Regenerate with `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_generate.py`; do not hand-edit generated sections.

Up: [[Reference/Modules/learnloop/field/_package|learnloop.field]] · Root: [[Module Catalog]] · Jump to [[#Public API|API]], [[#Who imports or calls it|callers]], [[#Tests that define behavior|tests]], or [[#Modification guidance|change guidance]].

## Why this module exists

`learnloop.field.claim_attempts` exists within [[Reference/Modules/learnloop/field/_package|learnloop.field]] to own the behavior summarized by its module contract: Later work on a claim's skill, as the learner field derives it at read (evidence packets §4.2, step EP1).

The authoritative system-level explanation remains in [[Architecture Overview]]; this note records where this source module participates rather than restating those concepts.

^module-purpose

## Source facts

| Fact | Value |
|---|---|
| Source | [src/learnloop/field/claim_attempts.py](../../../../../../src/learnloop/field/claim_attempts.py) |
| Source lines | 57 |
| Owning package | [[Reference/Modules/learnloop/field/_package|learnloop.field]] |
| Architecture layer | `domain` |
| Refactor status | `ACTIVE` |

## Public API

- `skill_attempts(connection: Any, vault: Any, *, as_of: str | None=None) -> tuple[SkillAttempt, ...]` ([source](../../../../../../src/learnloop/field/claim_attempts.py), line 22) — Every attempt the field derives (``as_of``: its ``completed_by`` rule), with the facets its graded criteria measured (canonical, after settled merges) and its surface group, in ``(created_at, id)`` order.
- `skill_attempt_source(connection: Any, vault: Any, *, as_of: str | None=None) -> SkillAttemptSource` ([source](../../../../../../src/learnloop/field/claim_attempts.py), line 43) — A claim card's ``since`` source over one derivation: read once, on the first card that asks.

### Explicit exports

`__all__` declares:

- `skill_attempt_source`
- `skill_attempts`

## Internal implementation anchors

- `_has_received(connection: Any) -> bool` ([source](../../../../../../src/learnloop/field/claim_attempts.py), line 39)

## Who imports or calls it

> [!note] Static evidence boundary
> “Calls” below means a direct call through a statically imported name that the AST can resolve. Registry, entry-point, reflection, and string-based dispatch can add runtime consumers.

No live LearnLoop module directly imports this module in the static graph.

## Dependencies

### LearnLoop dependencies

- [[Reference/Modules/learnloop/diagnosis/claims|learnloop.diagnosis.claims]] — imports `SkillAttempt`, `SkillAttemptSource`; calls `SkillAttempt`
- [[Reference/Modules/learnloop/field/outcomes|learnloop.field.outcomes]] — imports `module`; calls `load_rows`

### Platform and third-party dependencies

- Standard library: `__future__`, `collections`, `typing`
- Third party: none imported directly

## Larger workflow participation

Use this module in context through:

- [[Process Model Output]]
- [[Inspect Persistent State]]

No live LearnLoop module imports it directly; its current reach is tests, repository tooling, dynamic registration, or explicit manual invocation where documented above.

The workflow notes own end-to-end sequencing; this reference owns only the module-level source map, contracts, and change surface.

## Tests that define behavior

- [tests/test_claim_cards.py](../../../../../../tests/test_claim_cards.py) — direct import
  - `test_since_lists_later_work_on_the_skill_including_after_the_last_rebuild`

## Modification guidance

- Make changes here when the responsibility remains claim attempts within learnloop.field; otherwise move the behavior to its owning boundary.
- Run the directly importing tests below, then the architecture/import-linter checks when imports or public ownership change.
- Treat `__all__` as an intentional compatibility surface and update consumers and documentation when it changes.

### Regeneration and review checklist

1. Modify [src/learnloop/field/claim_attempts.py](../../../../../../src/learnloop/field/claim_attempts.py) and its owning tests.
2. Regenerate [[Module Catalog]] so imports, symbols, source provenance, and test anchors remain current.
3. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_validate.py`.
4. If ownership or workflow behavior changed, update the linked canonical concept or workflow note—not a duplicate explanation here.
