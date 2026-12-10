---
title: "learnloop.ops.calibration"
type: "module-reference"
status: "current"
refactor_status: "ACTIVE"
version: "1.0.0"
source_path: "src/learnloop/ops/calibration.py"
source_paths:
  - "src/learnloop/ops/calibration.py"
generated: true
generated_at: "2026-11-02"
package: "learnloop.ops"
layer: "domain"
concepts:
  - "State and Persistence"
  - "Configuration"
workflows:
  - "Doctor Migrations and Recovery"
aliases:
  - "learnloop.ops.calibration module"
  - "src/learnloop/ops/calibration.py"
tags:
  - "docs/module"
  - "architecture/reference"
  - "refactor/active"
  - "layer/domain"
  - "package/learnloop-ops"
---

# `learnloop.ops.calibration`

> [!info] Generated source reference
> Facts in this note are generated from the Python AST and repository tests, at the commit in [[Reference/_generated|Generated Reference Provenance]]. Purpose and change guidance are conservative inferences from those facts. Regenerate with `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_generate.py`; do not hand-edit generated sections.

Up: [[Reference/Modules/learnloop/ops/_package|learnloop.ops]] · Root: [[Module Catalog]] · Jump to [[#Public API|API]], [[#Who imports or calls it|callers]], [[#Tests that define behavior|tests]], or [[#Modification guidance|change guidance]].

## Why this module exists

`learnloop.ops.calibration` exists within [[Reference/Modules/learnloop/ops/_package|learnloop.ops]] to own the behavior summarized by its module contract: Import calibration and publish the history it reinterprets in one transaction.

The authoritative system-level explanation remains in [[State and Persistence]], [[Configuration]]; this note records where this source module participates rather than restating those concepts.

^module-purpose

## Source facts

| Fact | Value |
|---|---|
| Source | [src/learnloop/ops/calibration.py](../../../../../../src/learnloop/ops/calibration.py) |
| Source lines | 184 |
| Owning package | [[Reference/Modules/learnloop/ops/_package|learnloop.ops]] |
| Architecture layer | `domain` |
| Refactor status | `ACTIVE` |

## Public API

- `import_calibration_bundle(vault: LoadedVault, repository: Repository, bundle: Mapping[str, Any], *, clock: Clock | None=None) -> dict[str, Any]` ([source](../../../../../../src/learnloop/ops/calibration.py), line 26) — Import and rebuild atomically; any failure rolls back the entire bundle.

## Internal implementation anchors

- `class _UnchangedProjection(Exception)` ([source](../../../../../../src/learnloop/ops/calibration.py), line 22) — Roll back a trial rebuild's writes while retaining the imported models.
- `_largest_movement(changes: list[dict[str, Any]]) -> dict[str, Any] | None` ([source](../../../../../../src/learnloop/ops/calibration.py), line 78)
- `_insert_bundle(repository: Repository, bundle: Mapping[str, Any], *, clock: Clock | None=None) -> list[str]` ([source](../../../../../../src/learnloop/ops/calibration.py), line 107) — Import a shipped grader-calibration bundle (warm priors for a grader's cold start).

## Who imports or calls it

> [!note] Static evidence boundary
> “Calls” below means a direct call through a statically imported name that the AST can resolve. Registry, entry-point, reflection, and string-based dispatch can add runtime consumers.

- [[Reference/Modules/learnloop/cli/calibration|learnloop.cli.calibration]] — imports `import_calibration_bundle`; statically calls `import_calibration_bundle`

## Dependencies

### LearnLoop dependencies

- [[Reference/Modules/learnloop/attempts/grader_calibration|learnloop.attempts.grader_calibration]] — imports `GRADER_OUTPUT_SCHEMA_VERSION`, `GRADING_PROMPT_VERSION`, `grader_identity_hash`, `model_content_hash`; calls `grader_identity_hash`, `model_content_hash`
- [[Reference/Modules/learnloop/clock|learnloop.clock]] — imports `Clock`
- [[Reference/Modules/learnloop/db/repositories|learnloop.db.repositories]] — imports `Repository`
- [[Reference/Modules/learnloop/substrate/activities|learnloop.substrate.activities]] — imports `canonical_json`; calls `canonical_json`
- [[Reference/Modules/learnloop/substrate/rebuild_orchestrator|learnloop.substrate.rebuild_orchestrator]] — imports `rebuild_all_derived_state`; calls `rebuild_all_derived_state`
- [[Reference/Modules/learnloop/substrate/shadow_rebuild|learnloop.substrate.shadow_rebuild]] — imports `learner_state_snapshot`, `semantic_diff`; calls `learner_state_snapshot`, `semantic_diff`
- [[Reference/Modules/learnloop/vault/models|learnloop.vault.models]] — imports `LoadedVault`

### Platform and third-party dependencies

- Standard library: `__future__`, `json`, `typing`
- Third party: none imported directly

## Larger workflow participation

Use this module in context through:

- [[Doctor Migrations and Recovery]]

Static participation evidence comes from [[Reference/Modules/learnloop/cli/calibration|learnloop.cli.calibration]].

The workflow notes own end-to-end sequencing; this reference owns only the module-level source map, contracts, and change surface.

## Tests that define behavior

- [tests/test_calibration_import_rebuild.py](../../../../../../tests/test_calibration_import_rebuild.py) — direct import

## Modification guidance

- Make changes here when the responsibility remains calibration within learnloop.ops; otherwise move the behavior to its owning boundary.
- Run the directly importing tests below, then the architecture/import-linter checks when imports or public ownership change.

### Regeneration and review checklist

1. Modify [src/learnloop/ops/calibration.py](../../../../../../src/learnloop/ops/calibration.py) and its owning tests.
2. Regenerate [[Module Catalog]] so imports, symbols, source provenance, and test anchors remain current.
3. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_validate.py`.
4. If ownership or workflow behavior changed, update the linked canonical concept or workflow note—not a duplicate explanation here.
