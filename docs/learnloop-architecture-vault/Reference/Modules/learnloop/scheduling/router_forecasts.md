---
title: "learnloop.scheduling.router_forecasts"
type: "module-reference"
status: "current"
refactor_status: "ACTIVE"
version: "1.0.0"
source_path: "src/learnloop/scheduling/router_forecasts.py"
source_paths:
  - "src/learnloop/scheduling/router_forecasts.py"
generated: true
generated_at: "2026-11-02"
package: "learnloop.scheduling"
layer: "domain"
concepts:
  - "Learning System"
workflows:
  - "Goals Exams and Certification Workflow"
aliases:
  - "learnloop.scheduling.router_forecasts module"
  - "src/learnloop/scheduling/router_forecasts.py"
tags:
  - "docs/module"
  - "architecture/reference"
  - "refactor/active"
  - "layer/domain"
  - "package/learnloop-scheduling"
---

# `learnloop.scheduling.router_forecasts`

> [!info] Generated source reference
> Facts in this note are generated from the Python AST and repository tests, at the commit in [[Reference/_generated|Generated Reference Provenance]]. Purpose and change guidance are conservative inferences from those facts. Regenerate with `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_generate.py`; do not hand-edit generated sections.

Up: [[Reference/Modules/learnloop/scheduling/_package|learnloop.scheduling]] · Root: [[Module Catalog]] · Jump to [[#Public API|API]], [[#Who imports or calls it|callers]], [[#Tests that define behavior|tests]], or [[#Modification guidance|change guidance]].

## Why this module exists

`learnloop.scheduling.router_forecasts` exists within [[Reference/Modules/learnloop/scheduling/_package|learnloop.scheduling]] to own the behavior summarized by its module contract: The router objective's per-option forecasts as prediction snapshots, read from the trace (evidence packets §7.7.3 item 3, step EP2).

The authoritative system-level explanation remains in [[Learning System]]; this note records where this source module participates rather than restating those concepts.

^module-purpose

## Source facts

| Fact | Value |
|---|---|
| Source | [src/learnloop/scheduling/router_forecasts.py](../../../../../../src/learnloop/scheduling/router_forecasts.py) |
| Source lines | 90 |
| Owning package | [[Reference/Modules/learnloop/scheduling/_package|learnloop.scheduling]] |
| Architecture layer | `domain` |
| Refactor status | `ACTIVE` |

## Public API

- `option_forecasts(connection: Any, decision_id: str) -> list[dict[str, Any]]` ([source](../../../../../../src/learnloop/scheduling/router_forecasts.py), line 42) — One snapshot per option and lag the decision's trace holds a forecast for; empty with no trace or none.

### Module constants

- `KIND` ([src/learnloop/scheduling/router_forecasts.py](../../../../../../src/learnloop/scheduling/router_forecasts.py), line 27)
- `EVENT` ([src/learnloop/scheduling/router_forecasts.py](../../../../../../src/learnloop/scheduling/router_forecasts.py), line 28)
- `RESOLVER` ([src/learnloop/scheduling/router_forecasts.py](../../../../../../src/learnloop/scheduling/router_forecasts.py), line 31)

### Explicit exports

`__all__` declares:

- `EVENT`
- `KIND`
- `RESOLVER`
- `option_forecasts`

## Internal implementation anchors

- `_packet(connection: Any, decision_id: str) -> str | None` ([source](../../../../../../src/learnloop/scheduling/router_forecasts.py), line 34)

## Who imports or calls it

> [!note] Static evidence boundary
> “Calls” below means a direct call through a statically imported name that the AST can resolve. Registry, entry-point, reflection, and string-based dispatch can add runtime consumers.

No live LearnLoop module directly imports this module in the static graph.

## Dependencies

### LearnLoop dependencies

- [[Reference/Modules/learnloop/db/evidence_cutoff|learnloop.db.evidence_cutoff]] — imports `Cutoff`
- [[Reference/Modules/learnloop/db/prediction_target|learnloop.db.prediction_target]] — imports `MEMBER_LEARNING_OBJECT`, `PredictionTarget`, `TargetMember`; calls `PredictionTarget`, `TargetMember`
- [[Reference/Modules/learnloop/db/stores/packets|learnloop.db.stores.packets]] — imports `module`
- [[Reference/Modules/learnloop/db/stores/router_objective|learnloop.db.stores.router_objective]] — imports `trace`; calls `trace`
- [[Reference/Modules/learnloop/router/requests|learnloop.router.requests]] — imports `module`
- [[Reference/Modules/learnloop/scheduling/prediction_snapshots|learnloop.scheduling.prediction_snapshots]] — imports `SNAPSHOT_SCHEMA`, `UNVERSIONED`, `binary_distribution`; calls `binary_distribution`

### Platform and third-party dependencies

- Standard library: `__future__`, `collections`, `typing`
- Third party: none imported directly

## Larger workflow participation

Use this module in context through:

- [[Goals Exams and Certification Workflow]]

No live LearnLoop module imports it directly; its current reach is tests, repository tooling, dynamic registration, or explicit manual invocation where documented above.

The workflow notes own end-to-end sequencing; this reference owns only the module-level source map, contracts, and change surface.

## Tests that define behavior

- [tests/test_ep2_packet_manifests.py](../../../../../../tests/test_ep2_packet_manifests.py) — direct import
  - `test_the_router_trace_forecasts_read_as_snapshots_linked_to_the_manifest`

## Modification guidance

- Change router forecasts policy here when scheduling owns the invariant; expose cross-domain use through public names and avoid new private or function-local dependency edges.
- Run the directly importing tests below, then the architecture/import-linter checks when imports or public ownership change.
- Treat `__all__` as an intentional compatibility surface and update consumers and documentation when it changes.

### Regeneration and review checklist

1. Modify [src/learnloop/scheduling/router_forecasts.py](../../../../../../src/learnloop/scheduling/router_forecasts.py) and its owning tests.
2. Regenerate [[Module Catalog]] so imports, symbols, source provenance, and test anchors remain current.
3. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_validate.py`.
4. If ownership or workflow behavior changed, update the linked canonical concept or workflow note—not a duplicate explanation here.
