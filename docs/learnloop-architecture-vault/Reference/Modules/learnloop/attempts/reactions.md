---
title: "learnloop.attempts.reactions"
type: "module-reference"
status: "current"
refactor_status: "ACTIVE"
version: "1.0.0"
source_path: "src/learnloop/attempts/reactions.py"
source_paths:
  - "src/learnloop/attempts/reactions.py"
generated: true
generated_at: "2026-11-02"
package: "learnloop.attempts"
layer: "domain"
concepts:
  - "Learning System"
workflows:
  - "Process Model Output"
  - "Inspect Persistent State"
aliases:
  - "learnloop.attempts.reactions module"
  - "src/learnloop/attempts/reactions.py"
tags:
  - "docs/module"
  - "architecture/reference"
  - "refactor/active"
  - "layer/domain"
  - "package/learnloop-attempts"
---

# `learnloop.attempts.reactions`

> [!info] Generated source reference
> Facts in this note are generated from the Python AST and repository tests, at the commit in [[Reference/_generated|Generated Reference Provenance]]. Purpose and change guidance are conservative inferences from those facts. Regenerate with `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_generate.py`; do not hand-edit generated sections.

Up: [[Reference/Modules/learnloop/attempts/_package|learnloop.attempts]] · Root: [[Module Catalog]] · Jump to [[#Public API|API]], [[#Who imports or calls it|callers]], [[#Tests that define behavior|tests]], or [[#Modification guidance|change guidance]].

## Why this module exists

`learnloop.attempts.reactions` exists within [[Reference/Modules/learnloop/attempts/_package|learnloop.attempts]] to own the behavior summarized by its module contract: 1-tap Metacognitive Friction Chips on attempts (``attempt_reactions``, WB3 DA7).

The authoritative system-level explanation remains in [[Learning System]]; this note records where this source module participates rather than restating those concepts.

^module-purpose

## Source facts

| Fact | Value |
|---|---|
| Source | [src/learnloop/attempts/reactions.py](../../../../../../src/learnloop/attempts/reactions.py) |
| Source lines | 220 |
| Owning package | [[Reference/Modules/learnloop/attempts/_package|learnloop.attempts]] |
| Architecture layer | `domain` |
| Refactor status | `ACTIVE` |

## Public API

- `lookup_return_bridge(connection: sqlite3.Connection, attempt_id: str) -> dict[str, Any] | None` ([source](../../../../../../src/learnloop/attempts/reactions.py), line 41) — Resolve the 1-click return bridge (anchored source passage + active desk + ``c``) for an attempt.
- `record_attempt_reaction(connection: sqlite3.Connection, attempt_id: str, reaction: str, *, clock: Clock | None=None) -> dict[str, Any]` ([source](../../../../../../src/learnloop/attempts/reactions.py), line 119) — Append a 1-tap metacognitive friction reaction onto ``attempt_reactions``.
- `reactions_for_attempt(connection: sqlite3.Connection, attempt_id: str) -> list[dict[str, Any]]` ([source](../../../../../../src/learnloop/attempts/reactions.py), line 162) — Return recorded reactions for ``attempt_id`` in chronological order.
- `format_reactions_for_llm_context(reactions: Sequence[str | Mapping[str, Any]], *, attempt_correctness: float | None=None) -> str` ([source](../../../../../../src/learnloop/attempts/reactions.py), line 184) — Render attempt reactions in plain words for ``TE0`` / Teacher / Companion LLM context.

### Module constants

- `VALID_REACTIONS` ([src/learnloop/attempts/reactions.py](../../../../../../src/learnloop/attempts/reactions.py), line 21)
- `RETURN_BRIDGE_REACTIONS` ([src/learnloop/attempts/reactions.py](../../../../../../src/learnloop/attempts/reactions.py), line 22)
- `REACTION_LABELS` ([src/learnloop/attempts/reactions.py](../../../../../../src/learnloop/attempts/reactions.py), line 23)

### Explicit exports

`__all__` declares:

- `REACTION_LABELS`
- `RETURN_BRIDGE_REACTIONS`
- `VALID_REACTIONS`
- `format_reactions_for_llm_context`
- `lookup_return_bridge`
- `reactions_for_attempt`
- `record_attempt_reaction`

## Internal implementation anchors

- `_table_exists(connection: sqlite3.Connection, table: str) -> bool` ([source](../../../../../../src/learnloop/attempts/reactions.py), line 31)

## Who imports or calls it

> [!note] Static evidence boundary
> “Calls” below means a direct call through a statically imported name that the AST can resolve. Registry, entry-point, reflection, and string-based dispatch can add runtime consumers.

- [[Reference/Modules/learnloop_sidecar/handlers/adherence|learnloop_sidecar.handlers.adherence]] — imports `record_attempt_reaction`; statically calls `record_attempt_reaction`

## Dependencies

### LearnLoop dependencies

- [[Reference/Modules/learnloop/clock|learnloop.clock]] — imports `Clock`, `utc_now_iso`; calls `utc_now_iso`

### Platform and third-party dependencies

- Standard library: `__future__`, `collections`, `sqlite3`, `typing`, `uuid`
- Third party: none imported directly

## Larger workflow participation

Use this module in context through:

- [[Process Model Output]]
- [[Inspect Persistent State]]

Static participation evidence comes from [[Reference/Modules/learnloop_sidecar/handlers/adherence|learnloop_sidecar.handlers.adherence]].

The workflow notes own end-to-end sequencing; this reference owns only the module-level source map, contracts, and change surface.

## Tests that define behavior

- [tests/test_wb3_adherence_and_practice.py](../../../../../../tests/test_wb3_adherence_and_practice.py) — direct import
  - `test_attempt_reactions_isolation_return_bridge_and_plain_word_rendering`

## Modification guidance

- Change reactions policy here when attempts owns the invariant; expose cross-domain use through public names and avoid new private or function-local dependency edges.
- Run the directly importing tests below, then the architecture/import-linter checks when imports or public ownership change.
- Treat `__all__` as an intentional compatibility surface and update consumers and documentation when it changes.

### Regeneration and review checklist

1. Modify [src/learnloop/attempts/reactions.py](../../../../../../src/learnloop/attempts/reactions.py) and its owning tests.
2. Regenerate [[Module Catalog]] so imports, symbols, source provenance, and test anchors remain current.
3. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_validate.py`.
4. If ownership or workflow behavior changed, update the linked canonical concept or workflow note—not a duplicate explanation here.
