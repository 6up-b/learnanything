---
title: "learnloop.curriculum.knowledge_map_transparency"
type: "module-reference"
status: "current"
refactor_status: "ACTIVE"
version: "1.0.0"
source_path: "src/learnloop/curriculum/knowledge_map_transparency.py"
source_paths:
  - "src/learnloop/curriculum/knowledge_map_transparency.py"
generated: true
generated_at: "2026-11-02"
package: "learnloop.curriculum"
layer: "domain"
concepts:
  - "Learning System"
workflows:
  - "Build a Study Map"
aliases:
  - "learnloop.curriculum.knowledge_map_transparency module"
  - "src/learnloop/curriculum/knowledge_map_transparency.py"
tags:
  - "docs/module"
  - "architecture/reference"
  - "refactor/active"
  - "layer/domain"
  - "package/learnloop-curriculum"
---

# `learnloop.curriculum.knowledge_map_transparency`

> [!info] Generated source reference
> Facts in this note are generated from the Python AST and repository tests, at the commit in [[Reference/_generated|Generated Reference Provenance]]. Purpose and change guidance are conservative inferences from those facts. Regenerate with `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_generate.py`; do not hand-edit generated sections.

Up: [[Reference/Modules/learnloop/curriculum/_package|learnloop.curriculum]] · Root: [[Module Catalog]] · Jump to [[#Public API|API]], [[#Who imports or calls it|callers]], [[#Tests that define behavior|tests]], or [[#Modification guidance|change guidance]].

## Why this module exists

`learnloop.curriculum.knowledge_map_transparency` exists within [[Reference/Modules/learnloop/curriculum/_package|learnloop.curriculum]] to own the behavior summarized by its module contract: Knowledge Map Transparency projections (spec §5 KM, WB3-6).

The authoritative system-level explanation remains in [[Learning System]]; this note records where this source module participates rather than restating those concepts.

^module-purpose

## Source facts

| Fact | Value |
|---|---|
| Source | [src/learnloop/curriculum/knowledge_map_transparency.py](../../../../../../src/learnloop/curriculum/knowledge_map_transparency.py) |
| Source lines | 812 |
| Owning package | [[Reference/Modules/learnloop/curriculum/_package|learnloop.curriculum]] |
| Architecture layer | `domain` |
| Refactor status | `ACTIVE` |

## Public API

- `progress_summary(connection: sqlite3.Connection, days: int=7, *, vault: Any=None, now: str | None=None, limit: int=4) -> dict[str, Any]` ([source](../../../../../../src/learnloop/curriculum/knowledge_map_transparency.py), line 112) — Compute the calm top strip ``Recently Moved to ●`` items + pending cold check count.
- `delta_snapshot(connection: sqlite3.Connection, window_days: int=7, *, vault: Any=None, now: str | None=None) -> dict[str, Any]` ([source](../../../../../../src/learnloop/curriculum/knowledge_map_transparency.py), line 325) — Compute before-depth at ``now - window_days`` vs.
- `capability_receipts(connection: sqlite3.Connection, facet_or_lo_id: str, *, vault: Any=None) -> dict[str, Any]` ([source](../../../../../../src/learnloop/curriculum/knowledge_map_transparency.py), line 583) — Ordered capability receipt timeline for a facet or learning object (spec §5 KM).
- `dependency_cone(connection: sqlite3.Connection, lo_id: str, *, vault: Any=None) -> dict[str, Any]` ([source](../../../../../../src/learnloop/curriculum/knowledge_map_transparency.py), line 687) — Compute upstream prerequisite cone and downstream unlock cone IDs for ``lo_id`` (or a facet ID).

### Module constants

- `_COLD_PASS_THRESHOLD` ([src/learnloop/curriculum/knowledge_map_transparency.py](../../../../../../src/learnloop/curriculum/knowledge_map_transparency.py), line 19)
- `_CERTIFIED_CREDIT` ([src/learnloop/curriculum/knowledge_map_transparency.py](../../../../../../src/learnloop/curriculum/knowledge_map_transparency.py), line 20)
- `_UNAIDED` ([src/learnloop/curriculum/knowledge_map_transparency.py](../../../../../../src/learnloop/curriculum/knowledge_map_transparency.py), line 21)
- `_UNAIDED_MARKS` ([src/learnloop/curriculum/knowledge_map_transparency.py](../../../../../../src/learnloop/curriculum/knowledge_map_transparency.py), line 22)

### Explicit exports

`__all__` declares:

- `capability_receipts`
- `delta_snapshot`
- `dependency_cone`
- `progress_summary`

## Internal implementation anchors

- `_table_exists(connection: sqlite3.Connection, table: str) -> bool` ([source](../../../../../../src/learnloop/curriculum/knowledge_map_transparency.py), line 25)
- `_rows_as_dicts(connection: sqlite3.Connection, sql: str, params: tuple[Any, ...]=()) -> list[dict[str, Any]]` ([source](../../../../../../src/learnloop/curriculum/knowledge_map_transparency.py), line 33)
- `_safe_json(raw: Any, default: Any) -> Any` ([source](../../../../../../src/learnloop/curriculum/knowledge_map_transparency.py), line 46)
- `_sigmoid(x: float) -> float` ([source](../../../../../../src/learnloop/curriculum/knowledge_map_transparency.py), line 58)
- `_is_cold_pass(row: dict[str, Any]) -> bool` ([source](../../../../../../src/learnloop/curriculum/knowledge_map_transparency.py), line 66)
- `_title_for(entity_id: str, vault: Any=None) -> str` ([source](../../../../../../src/learnloop/curriculum/knowledge_map_transparency.py), line 75)
- `_lo_facets_map(vault: Any=None) -> tuple[dict[str, set[str]], dict[str, set[str]]]` ([source](../../../../../../src/learnloop/curriculum/knowledge_map_transparency.py), line 87) — Return ``(lo_to_facets, facet_to_los)`` from vault blueprints when available.
- `_attempt_rows(connection: sqlite3.Connection) -> list[dict[str, Any]]` ([source](../../../../../../src/learnloop/curriculum/knowledge_map_transparency.py), line 229) — Every attempt, oldest first, with its surprise row's posterior delta when there is one.
- `_facet_canonical_state(connection: sqlite3.Connection, cutoff_iso: str, facet_ids: set[str], current_demo: set[str], before_demo: set[str]) -> dict[str, float]` ([source](../../../../../../src/learnloop/curriculum/knowledge_map_transparency.py), line 256) — The facets' current recall from ``facet_recall_state`` (returned), and their certification from ``facet_capability_evidence`` (added to the demonstrated sets); every facet seen joins ``facet_ids``.
- `_beta_depth(stats: list[float] | None) -> float` ([source](../../../../../../src/learnloop/curriculum/knowledge_map_transparency.py), line 301)
- `_delta_entry(entity_id: str, vault: Any, before: float, current: float, was_demo: bool, now_demo: bool) -> dict[str, Any]` ([source](../../../../../../src/learnloop/curriculum/knowledge_map_transparency.py), line 311)
- `_receipt_indexes(connection: sqlite3.Connection, target: str) -> tuple[list[dict[str, Any]], dict[str, dict[str, Any]], set[str], dict[str, dict[str, Any]], set[str]]` ([source](../../../../../../src/learnloop/curriculum/knowledge_map_transparency.py), line 464) — What a receipt timeline joins its attempts to: the pad submissions (all, and by attempt), the spoken blocks, the check administrations by attempt, and the attempts whose trace exercised ``target``.
- `_attempt_stage(row: dict[str, Any], pad_sub: dict[str, Any] | None, is_spoken: bool) -> tuple[str, str, str]` ([source](../../../../../../src/learnloop/curriculum/knowledge_map_transparency.py), line 513) — An attempt's place on the receipt timeline: its stage, symbol and label.
- `_standalone_submission_receipts(all_pad_subs: list[dict[str, Any]], seen_submission_ids: set[str], spoken_block_ids: set[str], target: str, related_los: set[str], vault: Any) -> list[dict[str, Any]]` ([source](../../../../../../src/learnloop/curriculum/knowledge_map_transparency.py), line 532) — Pad submissions with no attempt row on the timeline yet (a teach-back still being graded), when they name a practice item of the target.

## Who imports or calls it

> [!note] Static evidence boundary
> “Calls” below means a direct call through a statically imported name that the AST can resolve. Registry, entry-point, reflection, and string-based dispatch can add runtime consumers.

- [[Reference/Modules/learnloop_sidecar/handlers/knowledge_map_v3|learnloop_sidecar.handlers.knowledge_map_v3]] — imports `capability_receipts`, `delta_snapshot`, `dependency_cone`, `progress_summary`; statically calls `capability_receipts`, `delta_snapshot`, `dependency_cone`, `progress_summary`

## Dependencies

### LearnLoop dependencies

- [[Reference/Modules/learnloop/clock|learnloop.clock]] — imports `parse_utc`, `utc_now_iso`; calls `parse_utc`, `utc_now_iso`
- [[Reference/Modules/learnloop/substrate/intervention_outcomes|learnloop.substrate.intervention_outcomes]] — imports `UNAIDED_TYPES`, `is_assisted`; calls `is_assisted`

### Platform and third-party dependencies

- Standard library: `__future__`, `collections`, `datetime`, `json`, `math`, `sqlite3`, `typing`
- Third party: none imported directly

## Larger workflow participation

Use this module in context through:

- [[Build a Study Map]]

Static participation evidence comes from [[Reference/Modules/learnloop_sidecar/handlers/knowledge_map_v3|learnloop_sidecar.handlers.knowledge_map_v3]].

The workflow notes own end-to-end sequencing; this reference owns only the module-level source map, contracts, and change surface.

## Tests that define behavior

- [tests/test_wb3_path_and_km.py](../../../../../../tests/test_wb3_path_and_km.py) — direct import
  - `test_a_helped_attempt_is_never_shown_as_demonstrated_cold`
  - `test_knowledge_map_transparency_projections_deterministic`

## Modification guidance

- Change knowledge map transparency policy here when curriculum owns the invariant; expose cross-domain use through public names and avoid new private or function-local dependency edges.
- Run the directly importing tests below, then the architecture/import-linter checks when imports or public ownership change.
- Treat `__all__` as an intentional compatibility surface and update consumers and documentation when it changes.

### Regeneration and review checklist

1. Modify [src/learnloop/curriculum/knowledge_map_transparency.py](../../../../../../src/learnloop/curriculum/knowledge_map_transparency.py) and its owning tests.
2. Regenerate [[Module Catalog]] so imports, symbols, source provenance, and test anchors remain current.
3. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_validate.py`.
4. If ownership or workflow behavior changed, update the linked canonical concept or workflow note—not a duplicate explanation here.
