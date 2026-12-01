---
title: "learnloop.desks.posture"
type: "module-reference"
status: "current"
refactor_status: "ACTIVE"
version: "1.0.0"
source_path: "src/learnloop/desks/posture.py"
source_paths:
  - "src/learnloop/desks/posture.py"
generated: true
generated_at: "2026-11-02"
package: "learnloop.desks"
layer: "domain"
concepts:
  - "Architecture Overview"
workflows:
  - "Initialize a Vault"
  - "Start a Learning Cycle"
aliases:
  - "learnloop.desks.posture module"
  - "src/learnloop/desks/posture.py"
tags:
  - "docs/module"
  - "architecture/reference"
  - "refactor/active"
  - "layer/domain"
  - "package/learnloop-desks"
---

# `learnloop.desks.posture`

> [!info] Generated source reference
> Facts in this note are generated from the Python AST and repository tests, at the commit in [[Reference/_generated|Generated Reference Provenance]]. Purpose and change guidance are conservative inferences from those facts. Regenerate with `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_generate.py`; do not hand-edit generated sections.

Up: [[Reference/Modules/learnloop/desks/_package|learnloop.desks]] · Root: [[Module Catalog]] · Jump to [[#Public API|API]], [[#Who imports or calls it|callers]], [[#Tests that define behavior|tests]], or [[#Modification guidance|change guidance]].

## Why this module exists

`learnloop.desks.posture` exists within [[Reference/Modules/learnloop/desks/_package|learnloop.desks]] to own the behavior summarized by its module contract: Desk & Goal posture management and One-Key 'Assemble for This Intention' (spec §2.5 RP5).

The authoritative system-level explanation remains in [[Architecture Overview]]; this note records where this source module participates rather than restating those concepts.

^module-purpose

## Source facts

| Fact | Value |
|---|---|
| Source | [src/learnloop/desks/posture.py](../../../../../../src/learnloop/desks/posture.py) |
| Source lines | 509 |
| Owning package | [[Reference/Modules/learnloop/desks/_package|learnloop.desks]] |
| Architecture layer | `domain` |
| Refactor status | `ACTIVE` |

## Public API

- `set_desk_posture(connection: sqlite3.Connection, desk_id: str, posture: str, *, now: str | None=None) -> dict[str, Any]` ([source](../../../../../../src/learnloop/desks/posture.py), line 55) — Set a Desk's workbench posture ('syllabus' | 'quest') and bump its version.
- `set_goal_posture(vault_dir: Path | str, goal_id: str, posture: str, *, now: str | None=None) -> dict[str, Any]` ([source](../../../../../../src/learnloop/desks/posture.py), line 95) — Persist a Goal's posture ('syllabus' | 'quest') in ``profile/goals.yaml`` atomically.
- `assemble_for_intent(connection: sqlite3.Connection, intent_kind: str, ref_id: str, posture: str | None=None, *, goal_id: str | None=None, extraction_id: str | None=None, source_id: str | None=None, span_id: str | None=None, title: str | None=None, include_reading_path: bool=False, now: str | None=None) -> dict[str, Any]` ([source](../../../../../../src/learnloop/desks/posture.py), line 353) — Auto-materialize or focus a ready Desk strip for an intention (spec §2.5 RP5).

### Module constants

- `VALID_POSTURES` ([src/learnloop/desks/posture.py](../../../../../../src/learnloop/desks/posture.py), line 23)
- `VALID_INTENT_KINDS` ([src/learnloop/desks/posture.py](../../../../../../src/learnloop/desks/posture.py), line 24)

### Explicit exports

`__all__` declares:

- `VALID_INTENT_KINDS`
- `VALID_POSTURES`
- `assemble_for_intent`
- `set_desk_posture`
- `set_goal_posture`

## Internal implementation anchors

- `_validate_posture(posture: str) -> str` ([source](../../../../../../src/learnloop/desks/posture.py), line 27)
- `_table_exists(connection: sqlite3.Connection, table: str) -> bool` ([source](../../../../../../src/learnloop/desks/posture.py), line 34)
- `_rows_as_dicts(connection: sqlite3.Connection, sql: str, params: tuple[Any, ...]=()) -> list[dict[str, Any]]` ([source](../../../../../../src/learnloop/desks/posture.py), line 42)
- `_write_goals_atomic(path: Path, data: dict[str, Any]) -> None` ([source](../../../../../../src/learnloop/desks/posture.py), line 88)
- `_resolve_intent_target(connection: sqlite3.Connection, intent_kind: str, ref_id: str, *, goal_id: str | None=None, extraction_id: str | None=None, source_id: str | None=None, span_id: str | None=None) -> dict[str, Any]` ([source](../../../../../../src/learnloop/desks/posture.py), line 132) — Resolve goal, primary source extraction, and anchor span from existing SQLite tables.
- `_find_or_create_desk(connection: sqlite3.Connection, *, goal_id: str | None, posture: str | None, intent_kind: str, title: str | None, now: str) -> tuple[dict[str, Any], bool, str]` ([source](../../../../../../src/learnloop/desks/posture.py), line 221)
- `_ensure_running_pad_id(connection: sqlite3.Connection, desk_id: str, title: str, now: str) -> str` ([source](../../../../../../src/learnloop/desks/posture.py), line 283)
- `_window_summary(row: dict[str, Any]) -> dict[str, Any]` ([source](../../../../../../src/learnloop/desks/posture.py), line 301)
- `_upsert_window(connection: sqlite3.Connection, desk_id: str, open_wins: list[dict[str, Any]], existing: dict[str, Any] | None, *, kind: str, spec: dict[str, Any], view: dict[str, Any], now: str, replace: bool) -> dict[str, Any]` ([source](../../../../../../src/learnloop/desks/posture.py), line 320) — Open a ``kind`` window at the strip's end, or bring an open one to this intention: ``replace`` rewrites its spec and view, otherwise the intention's view keys are merged into the window's own view.

## Who imports or calls it

> [!note] Static evidence boundary
> “Calls” below means a direct call through a statically imported name that the AST can resolve. Registry, entry-point, reflection, and string-based dispatch can add runtime consumers.

- [[Reference/Modules/learnloop_sidecar/handlers/path_v3|learnloop_sidecar.handlers.path_v3]] — imports `assemble_for_intent`, `set_desk_posture`, `set_goal_posture`; statically calls `assemble_for_intent`, `set_desk_posture`, `set_goal_posture`

## Dependencies

### LearnLoop dependencies

- [[Reference/Modules/learnloop/clock|learnloop.clock]] — imports `utc_now_iso`; calls `utc_now_iso`
- [[Reference/Modules/learnloop/db/stores/desks|learnloop.db.stores.desks]] — imports `module`; calls `desk`, `insert_desk`, `insert_window`, `open_desks`, `open_windows`, `update_desk`, `update_window`, `window`
- [[Reference/Modules/learnloop/db/stores/pad_reads|learnloop.db.stores.pad_reads]] — imports `module`; calls `running_pad_ids`
- [[Reference/Modules/learnloop/db/stores/pads|learnloop.db.stores.pads]] — imports `module`; calls `insert_pad`
- [[Reference/Modules/learnloop/vault/yaml_io|learnloop.vault.yaml_io]] — imports `read_yaml`, `yaml_to_string`; calls `read_yaml`, `yaml_to_string`
- [[Reference/Modules/learnloop/vault_lock|learnloop.vault_lock]] — imports `vault_mutation_lock`; calls `vault_mutation_lock`

### Platform and third-party dependencies

- Standard library: `__future__`, `json`, `os`, `pathlib`, `sqlite3`, `typing`, `uuid`
- Third party: none imported directly

## Larger workflow participation

Use this module in context through:

- [[Initialize a Vault]]
- [[Start a Learning Cycle]]

Static participation evidence comes from [[Reference/Modules/learnloop_sidecar/handlers/path_v3|learnloop_sidecar.handlers.path_v3]].

The workflow notes own end-to-end sequencing; this reference owns only the module-level source map, contracts, and change surface.

## Tests that define behavior

- [tests/test_wb3_path_and_km.py](../../../../../../tests/test_wb3_path_and_km.py) — direct import
  - `test_desk_and_goal_posture_and_assemble_for_intent`

## Modification guidance

- Make changes here when the responsibility remains posture within learnloop.desks; otherwise move the behavior to its owning boundary.
- Run the directly importing tests below, then the architecture/import-linter checks when imports or public ownership change.
- Treat `__all__` as an intentional compatibility surface and update consumers and documentation when it changes.

### Regeneration and review checklist

1. Modify [src/learnloop/desks/posture.py](../../../../../../src/learnloop/desks/posture.py) and its owning tests.
2. Regenerate [[Module Catalog]] so imports, symbols, source provenance, and test anchors remain current.
3. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_validate.py`.
4. If ownership or workflow behavior changed, update the linked canonical concept or workflow note—not a duplicate explanation here.
