---
title: "learnloop.substrate.activity_patterns"
type: "module-reference"
status: "current"
refactor_status: "ACTIVE"
version: "1.0.0"
source_path: "src/learnloop/substrate/activity_patterns.py"
source_paths:
  - "src/learnloop/substrate/activity_patterns.py"
generated: true
generated_at: "2026-11-02"
package: "learnloop.substrate"
layer: "domain"
concepts:
  - "Learning System"
  - "State and Persistence"
workflows:
  - "Inspect Persistent State"
  - "Rebuild and Shadow Compare"
aliases:
  - "learnloop.substrate.activity_patterns module"
  - "src/learnloop/substrate/activity_patterns.py"
tags:
  - "docs/module"
  - "architecture/reference"
  - "refactor/active"
  - "layer/domain"
  - "package/learnloop-substrate"
---

# `learnloop.substrate.activity_patterns`

> [!info] Generated source reference
> Facts in this note are generated from the Python AST and repository tests, at the commit in [[Reference/_generated|Generated Reference Provenance]]. Purpose and change guidance are conservative inferences from those facts. Regenerate with `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_generate.py`; do not hand-edit generated sections.

Up: [[Reference/Modules/learnloop/substrate/_package|learnloop.substrate]] · Root: [[Module Catalog]] · Jump to [[#Public API|API]], [[#Who imports or calls it|callers]], [[#Tests that define behavior|tests]], or [[#Modification guidance|change guidance]].

## Why this module exists

`learnloop.substrate.activity_patterns` exists within [[Reference/Modules/learnloop/substrate/_package|learnloop.substrate]] to own the behavior summarized by its module contract: Capability aliases, TaskFeatures, and the ActivityPattern registry.

The authoritative system-level explanation remains in [[Learning System]], [[State and Persistence]]; this note records where this source module participates rather than restating those concepts.

^module-purpose

## Source facts

| Fact | Value |
|---|---|
| Source | [src/learnloop/substrate/activity_patterns.py](../../../../../../src/learnloop/substrate/activity_patterns.py) |
| Source lines | 573 |
| Owning package | [[Reference/Modules/learnloop/substrate/_package|learnloop.substrate]] |
| Architecture layer | `domain` |
| Refactor status | `ACTIVE` |

## Public API

- `class InvalidPattern(Exception)` ([source](../../../../../../src/learnloop/substrate/activity_patterns.py), line 107) — A pattern version declared a value outside a closed vocabulary.
- `class InvalidCoordinationUse(Exception)` ([source](../../../../../../src/learnloop/substrate/activity_patterns.py), line 111) — ``coordination`` used outside a blueprint integration component / whole-task criterion that cites one.
- `class UnknownPatternVersion(Exception)` ([source](../../../../../../src/learnloop/substrate/activity_patterns.py), line 116)
  - `__init__(self, pattern_version_id: str)` (line 117; internal)
- `class ActivityPatternVersion` ([source](../../../../../../src/learnloop/substrate/activity_patterns.py), line 127)
  - `as_dict(self) -> dict[str, Any]` (line 148; public)
- `ensure_capability_alias_registry(repository: Repository, *, registry_version: int=CAPABILITY_ALIAS_REGISTRY_VERSION, aliases: Mapping[str, str | None] | None=None, clock: Clock | None=None) -> None` ([source](../../../../../../src/learnloop/substrate/activity_patterns.py), line 156) — Seed the versioned capability-alias registry (idempotent).
- `map_capability(repository: Repository, legacy_value: str, *, registry_version: int=CAPABILITY_ALIAS_REGISTRY_VERSION) -> str` ([source](../../../../../../src/learnloop/substrate/activity_patterns.py), line 176) — Map a legacy capability value to the closed vocabulary.
- `ensure_builtin_task_feature_schema(repository: Repository, *, schema_slug: str='p1_launch', version: int=TASK_FEATURE_SCHEMA_VERSION, clock: Clock | None=None) -> str` ([source](../../../../../../src/learnloop/substrate/activity_patterns.py), line 198)
- `validate_task_features(repository: Repository, schema_version_id: str, features: Mapping[str, Any]) -> tuple[bool, list[str]]` ([source](../../../../../../src/learnloop/substrate/activity_patterns.py), line 215) — Validate a TaskFeature vector against a schema version.
- `register_pattern_version(repository: Repository, *, pattern_slug: str, fields: Mapping[str, Any], status: str='draft', clock: Clock | None=None) -> ActivityPatternVersion` ([source](../../../../../../src/learnloop/substrate/activity_patterns.py), line 328) — Register an immutable, content-addressed pattern version.
- `candidate_within_bounds(version: ActivityPatternVersion, *, purpose: str | None=None, operation: str | None=None, capability: str | None=None, target_kind: str | None=None) -> bool` ([source](../../../../../../src/learnloop/substrate/activity_patterns.py), line 363) — Fail closed: a candidate that invents an operation, capability, target kind, or purpose outside the pattern's declared bounds is rejected.
- `routing_metadata(version: ActivityPatternVersion) -> dict[str, Any]` ([source](../../../../../../src/learnloop/substrate/activity_patterns.py), line 394) — The "why this activity?" routing DTO.
- `evidence_semantics(version: ActivityPatternVersion) -> dict[str, Any]` ([source](../../../../../../src/learnloop/substrate/activity_patterns.py), line 417) — The ONLY projection-facing DTO this module exposes.
- `ensure_builtin_patterns(repository: Repository, *, clock: Clock | None=None) -> dict[str, ActivityPatternVersion]` ([source](../../../../../../src/learnloop/substrate/activity_patterns.py), line 504) — Seed the reviewed launch patterns, idempotent + content-addressed (mirrors ``ensure_builtin_schemas``).

### Module constants

- `CAPABILITIES` ([src/learnloop/substrate/activity_patterns.py](../../../../../../src/learnloop/substrate/activity_patterns.py), line 32)
- `OPERATIONS` ([src/learnloop/substrate/activity_patterns.py](../../../../../../src/learnloop/substrate/activity_patterns.py), line 37)
- `LEARNING_PROCESSES` ([src/learnloop/substrate/activity_patterns.py](../../../../../../src/learnloop/substrate/activity_patterns.py), line 42)
- `PURPOSES` ([src/learnloop/substrate/activity_patterns.py](../../../../../../src/learnloop/substrate/activity_patterns.py), line 57)
- `CALIBRATION_STATUSES` ([src/learnloop/substrate/activity_patterns.py](../../../../../../src/learnloop/substrate/activity_patterns.py), line 59)
- `LEGACY_UNMAPPED` ([src/learnloop/substrate/activity_patterns.py](../../../../../../src/learnloop/substrate/activity_patterns.py), line 63)
- `CAPABILITY_ALIAS_REGISTRY_VERSION` ([src/learnloop/substrate/activity_patterns.py](../../../../../../src/learnloop/substrate/activity_patterns.py), line 66)
- `TASK_FEATURE_SCHEMA_VERSION` ([src/learnloop/substrate/activity_patterns.py](../../../../../../src/learnloop/substrate/activity_patterns.py), line 67)
- `_TASK_FEATURE_DIMENSIONS` ([src/learnloop/substrate/activity_patterns.py](../../../../../../src/learnloop/substrate/activity_patterns.py), line 70)
- `_LEGACY_ALIASES` ([src/learnloop/substrate/activity_patterns.py](../../../../../../src/learnloop/substrate/activity_patterns.py), line 92)
- `_EVIDENCE_INPUT_KEYS` ([src/learnloop/substrate/activity_patterns.py](../../../../../../src/learnloop/substrate/activity_patterns.py), line 408)

## Internal implementation anchors

- `_validate_pattern_fields(fields: Mapping[str, Any]) -> None` ([source](../../../../../../src/learnloop/substrate/activity_patterns.py), line 252)
- `_pattern_content_hash(pattern_slug: str, fields: Mapping[str, Any]) -> str` ([source](../../../../../../src/learnloop/substrate/activity_patterns.py), line 275)
- `_fields_to_columns(fields: Mapping[str, Any]) -> dict[str, Any]` ([source](../../../../../../src/learnloop/substrate/activity_patterns.py), line 304)
- `_launch_pattern_defs() -> dict[str, dict[str, Any]]` ([source](../../../../../../src/learnloop/substrate/activity_patterns.py), line 436) — The reviewed launch patterns.
- `_row_to_version(row: Mapping[str, Any], pattern_slug: str) -> ActivityPatternVersion` ([source](../../../../../../src/learnloop/substrate/activity_patterns.py), line 531)
- `_pattern_slug_for(repository: Repository, pattern_id: str) -> str` ([source](../../../../../../src/learnloop/substrate/activity_patterns.py), line 561)
- `_load_version(repository: Repository, pattern_version_id: str) -> ActivityPatternVersion` ([source](../../../../../../src/learnloop/substrate/activity_patterns.py), line 569)

## Who imports or calls it

> [!note] Static evidence boundary
> “Calls” below means a direct call through a statically imported name that the AST can resolve. Registry, entry-point, reflection, and string-based dispatch can add runtime consumers.

- [[Reference/Modules/learnloop/content/authoring/exercise_authoring|learnloop.content.authoring.exercise_authoring]] — imports `LEGACY_UNMAPPED`, `ensure_builtin_task_feature_schema`, `ensure_capability_alias_registry`, `map_capability`, `validate_task_features`; statically calls `ensure_builtin_task_feature_schema`, `ensure_capability_alias_registry`, `map_capability`, `validate_task_features`
- [[Reference/Modules/learnloop/content/authoring/practice_generation|learnloop.content.authoring.practice_generation]] — imports `LEGACY_UNMAPPED`, `ensure_capability_alias_registry`, `map_capability`; statically calls `ensure_capability_alias_registry`, `map_capability`
- [[Reference/Modules/learnloop/curriculum/depth_edge_authoring|learnloop.curriculum.depth_edge_authoring]] — imports `LEGACY_UNMAPPED`, `ensure_builtin_task_feature_schema`, `ensure_capability_alias_registry`, `map_capability`; statically calls `ensure_builtin_task_feature_schema`, `ensure_capability_alias_registry`, `map_capability`
- [[Reference/Modules/learnloop/curriculum/depth_rungs|learnloop.curriculum.depth_rungs]] — imports `LEGACY_UNMAPPED`, `ensure_builtin_task_feature_schema`, `ensure_capability_alias_registry`, `map_capability`, `validate_task_features`; statically calls `ensure_builtin_task_feature_schema`, `ensure_capability_alias_registry`, `map_capability`, `validate_task_features`
- [[Reference/Modules/learnloop/curriculum/rung_backfill|learnloop.curriculum.rung_backfill]] — imports `LEGACY_UNMAPPED`, `ensure_builtin_task_feature_schema`, `ensure_capability_alias_registry`, `map_capability`, `validate_task_features`; statically calls `ensure_builtin_task_feature_schema`, `ensure_capability_alias_registry`, `map_capability`, `validate_task_features`

## Dependencies

### LearnLoop dependencies

- [[Reference/Modules/learnloop/clock|learnloop.clock]] — imports `Clock`
- [[Reference/Modules/learnloop/db/repositories|learnloop.db.repositories]] — imports `Repository`
- [[Reference/Modules/learnloop/substrate/activities|learnloop.substrate.activities]] — imports `canonical_hash`, `canonical_json`; calls `canonical_hash`, `canonical_json`

### Platform and third-party dependencies

- Standard library: `__future__`, `dataclasses`, `json`, `typing`
- Third party: none imported directly

## Larger workflow participation

Use this module in context through:

- [[Inspect Persistent State]]
- [[Rebuild and Shadow Compare]]

Static participation evidence comes from [[Reference/Modules/learnloop/content/authoring/exercise_authoring|learnloop.content.authoring.exercise_authoring]], [[Reference/Modules/learnloop/content/authoring/practice_generation|learnloop.content.authoring.practice_generation]], [[Reference/Modules/learnloop/curriculum/depth_edge_authoring|learnloop.curriculum.depth_edge_authoring]], [[Reference/Modules/learnloop/curriculum/depth_rungs|learnloop.curriculum.depth_rungs]], [[Reference/Modules/learnloop/curriculum/rung_backfill|learnloop.curriculum.rung_backfill]].

The workflow notes own end-to-end sequencing; this reference owns only the module-level source map, contracts, and change surface.

## Tests that define behavior

- [tests/test_activity_contract_extensions.py](../../../../../../tests/test_activity_contract_extensions.py) — direct import
- [tests/test_activity_patterns.py](../../../../../../tests/test_activity_patterns.py) — direct import
  - `test_candidate_out_of_bounds_fails_closed`
  - `test_coordination_requires_integration_component`
  - `test_ensure_builtin_patterns_idempotent`
  - `test_invalid_capability_fails_new_authoring`
  - `test_invalid_operation_and_learning_process_fail`
  - `test_learning_process_excluded_from_evidence_dto`
  - `test_map_capability_identity_alias_and_unmapped`
  - `test_task_feature_validation`

## Modification guidance

- Change activity patterns policy here when substrate owns the invariant; expose cross-domain use through public names and avoid new private or function-local dependency edges.
- Run the directly importing tests below, then the architecture/import-linter checks when imports or public ownership change.

### Regeneration and review checklist

1. Modify [src/learnloop/substrate/activity_patterns.py](../../../../../../src/learnloop/substrate/activity_patterns.py) and its owning tests.
2. Regenerate [[Module Catalog]] so imports, symbols, source provenance, and test anchors remain current.
3. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_validate.py`.
4. If ownership or workflow behavior changed, update the linked canonical concept or workflow note—not a duplicate explanation here.
