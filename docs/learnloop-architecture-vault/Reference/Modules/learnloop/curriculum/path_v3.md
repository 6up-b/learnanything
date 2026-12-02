---
title: "learnloop.curriculum.path_v3"
type: "module-reference"
status: "current"
refactor_status: "ACTIVE"
version: "1.0.0"
source_path: "src/learnloop/curriculum/path_v3.py"
source_paths:
  - "src/learnloop/curriculum/path_v3.py"
generated: true
generated_at: "2026-11-02"
package: "learnloop.curriculum"
layer: "domain"
concepts:
  - "Learning System"
workflows:
  - "Build a Study Map"
aliases:
  - "learnloop.curriculum.path_v3 module"
  - "src/learnloop/curriculum/path_v3.py"
tags:
  - "docs/module"
  - "architecture/reference"
  - "refactor/active"
  - "layer/domain"
  - "package/learnloop-curriculum"
---

# `learnloop.curriculum.path_v3`

> [!info] Generated source reference
> Facts in this note are generated from the Python AST and repository tests, at the commit in [[Reference/_generated|Generated Reference Provenance]]. Purpose and change guidance are conservative inferences from those facts. Regenerate with `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_generate.py`; do not hand-edit generated sections.

Up: [[Reference/Modules/learnloop/curriculum/_package|learnloop.curriculum]] · Root: [[Module Catalog]] · Jump to [[#Public API|API]], [[#Who imports or calls it|callers]], [[#Tests that define behavior|tests]], or [[#Modification guidance|change guidance]].

## Why this module exists

`learnloop.curriculum.path_v3` exists within [[Reference/Modules/learnloop/curriculum/_package|learnloop.curriculum]] to own the behavior summarized by its module contract: Reading Path v3 helpers: Marimo asymmetric dependency tracing (RP3) and Timeful multi-pass state (RP4).

The authoritative system-level explanation remains in [[Learning System]]; this note records where this source module participates rather than restating those concepts.

^module-purpose

## Source facts

| Fact | Value |
|---|---|
| Source | [src/learnloop/curriculum/path_v3.py](../../../../../../src/learnloop/curriculum/path_v3.py) |
| Source lines | 747 |
| Owning package | [[Reference/Modules/learnloop/curriculum/_package|learnloop.curriculum]] |
| Architecture layer | `domain` |
| Refactor status | `ACTIVE` |

## Public API

- `dependency_trace(connection: sqlite3.Connection, goal_id: str, target_lo_id: str, *, vault: Any=None) -> dict[str, Any]` ([source](../../../../../../src/learnloop/curriculum/path_v3.py), line 314) — Compute asymmetric upstream blockers and downstream unlocks for ``target_lo_id`` in ``goal_id`` (RP3).
- `compute_pass2_eligibility(connection: sqlite3.Connection, extraction_id: str, section_id: str, *, goal_id: str | None=None, now: str | None=None, min_days: int=PASS2_MIN_DAYS) -> dict[str, Any]` ([source](../../../../../../src/learnloop/curriculum/path_v3.py), line 533) — Check whether Pass 2 (Contrast & Transfer) is unlocked for ``(extraction_id, section_id)``.
- `get_pass_state(connection: sqlite3.Connection, extraction_id: str, section_id: str, *, goal_id: str | None=None, now: str | None=None, min_days: int=PASS2_MIN_DAYS) -> dict[str, Any]` ([source](../../../../../../src/learnloop/curriculum/path_v3.py), line 610) — Read current Timeful pass state (Pass 1 pre-questions + Pass 2 eligibility) for a section.
- `record_pass1_complete(connection: sqlite3.Connection, extraction_id: str, section_id: str, *, goal_id: str | None=None, pre_questions: list[Any] | None=None, completed_at: str | None=None, min_days: int=PASS2_MIN_DAYS) -> dict[str, Any]` ([source](../../../../../../src/learnloop/curriculum/path_v3.py), line 662) — Record Pass 1 completion (and optional pre-questions) in ``reading_path_section_passes``.

### Module constants

- `PASS2_MIN_DAYS` ([src/learnloop/curriculum/path_v3.py](../../../../../../src/learnloop/curriculum/path_v3.py), line 21)
- `_COLD_PASS_THRESHOLD` ([src/learnloop/curriculum/path_v3.py](../../../../../../src/learnloop/curriculum/path_v3.py), line 24)
- `_UNAIDED` ([src/learnloop/curriculum/path_v3.py](../../../../../../src/learnloop/curriculum/path_v3.py), line 26)
- `_UNAIDED_MARKS` ([src/learnloop/curriculum/path_v3.py](../../../../../../src/learnloop/curriculum/path_v3.py), line 27)

### Explicit exports

`__all__` declares:

- `PASS2_MIN_DAYS`
- `compute_pass2_eligibility`
- `dependency_trace`
- `get_pass_state`
- `record_pass1_complete`

## Internal implementation anchors

- `_table_exists(connection: sqlite3.Connection, table: str) -> bool` ([source](../../../../../../src/learnloop/curriculum/path_v3.py), line 30)
- `_rows_as_dicts(connection: sqlite3.Connection, sql: str, params: tuple[Any, ...]=()) -> list[dict[str, Any]]` ([source](../../../../../../src/learnloop/curriculum/path_v3.py), line 38)
- `_safe_json_list(raw: Any) -> list[Any]` ([source](../../../../../../src/learnloop/curriculum/path_v3.py), line 51)
- `_sigmoid(x: float) -> float` ([source](../../../../../../src/learnloop/curriculum/path_v3.py), line 63)
- `_lo_readiness_map(connection: sqlite3.Connection, *, vault: Any=None) -> dict[str, str]` ([source](../../../../../../src/learnloop/curriculum/path_v3.py), line 71) — Classify each known LO as 'demonstrated' | 'in_progress' | 'untested' purely from SQLite/vault.
- `_read_sections_set(connection: sqlite3.Connection) -> set[tuple[str, str]]` ([source](../../../../../../src/learnloop/curriculum/path_v3.py), line 136) — Sections with observed reading progress in SQLite.
- `_build_dependency_graph(connection: sqlite3.Connection, goal_id: str | None, *, vault: Any=None) -> tuple[dict[str, set[str]], dict[str, set[str]], dict[str, dict[str, Any]], dict[str, str]]` ([source](../../../../../../src/learnloop/curriculum/path_v3.py), line 159) — Build directed prereq -> dependent adjacency maps, primary sections, and LO titles.
- `_fetch_section_passes(connection: sqlite3.Connection, extraction_id: str, section_id: str, *, goal_id: str | None=None) -> list[dict[str, Any]]` ([source](../../../../../../src/learnloop/curriculum/path_v3.py), line 430)
- `_find_sibling_sections_read(connection: sqlite3.Connection, extraction_id: str, section_id: str, *, goal_id: str | None=None) -> list[dict[str, str]]` ([source](../../../../../../src/learnloop/curriculum/path_v3.py), line 462) — Find distinct sibling or downstream sections read besides ``(extraction_id, section_id)``.

## Who imports or calls it

> [!note] Static evidence boundary
> “Calls” below means a direct call through a statically imported name that the AST can resolve. Registry, entry-point, reflection, and string-based dispatch can add runtime consumers.

- [[Reference/Modules/learnloop_sidecar/handlers/path_v3|learnloop_sidecar.handlers.path_v3]] — imports `dependency_trace`, `get_pass_state`, `record_pass1_complete`; statically calls `dependency_trace`, `get_pass_state`, `record_pass1_complete`

## Dependencies

### LearnLoop dependencies

- [[Reference/Modules/learnloop/clock|learnloop.clock]] — imports `parse_utc`, `utc_now_iso`; calls `parse_utc`, `utc_now_iso`
- [[Reference/Modules/learnloop/substrate/intervention_outcomes|learnloop.substrate.intervention_outcomes]] — imports `UNAIDED_TYPES`

### Platform and third-party dependencies

- Standard library: `__future__`, `collections`, `datetime`, `json`, `math`, `sqlite3`, `typing`, `uuid`
- Third party: none imported directly

## Larger workflow participation

Use this module in context through:

- [[Build a Study Map]]

Static participation evidence comes from [[Reference/Modules/learnloop_sidecar/handlers/path_v3|learnloop_sidecar.handlers.path_v3]].

The workflow notes own end-to-end sequencing; this reference owns only the module-level source map, contracts, and change surface.

## Tests that define behavior

- [tests/test_wb3_path_and_km.py](../../../../../../tests/test_wb3_path_and_km.py) — direct import
  - `test_a_helped_attempt_is_never_shown_as_demonstrated_cold`
  - `test_dependency_trace_returns_upstream_blockers_and_downstream_unlocks`
  - `test_timeful_pass1_and_pass2_eligibility`

## Modification guidance

- Change path v3 policy here when curriculum owns the invariant; expose cross-domain use through public names and avoid new private or function-local dependency edges.
- Run the directly importing tests below, then the architecture/import-linter checks when imports or public ownership change.
- Treat `__all__` as an intentional compatibility surface and update consumers and documentation when it changes.

### Regeneration and review checklist

1. Modify [src/learnloop/curriculum/path_v3.py](../../../../../../src/learnloop/curriculum/path_v3.py) and its owning tests.
2. Regenerate [[Module Catalog]] so imports, symbols, source provenance, and test anchors remain current.
3. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_validate.py`.
4. If ownership or workflow behavior changed, update the linked canonical concept or workflow note—not a duplicate explanation here.
