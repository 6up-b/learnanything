---
title: "learnloop.followup_serve — Package Map"
type: "package-map"
status: "current"
refactor_status: "ACTIVE"
version: "1.0.0"
source_paths:
  - "src/learnloop/followup_serve/__init__.py"
  - "src/learnloop/followup_serve/delayed_access.py"
  - "src/learnloop/followup_serve/gates.py"
  - "src/learnloop/followup_serve/identity.py"
  - "src/learnloop/followup_serve/marks.py"
  - "src/learnloop/followup_serve/publish.py"
  - "src/learnloop/followup_serve/queue.py"
  - "src/learnloop/followup_serve/workflow.py"
generated: true
generated_at: "2026-11-02"
package: "learnloop.followup_serve"
layer: "domain"
concepts:
  - "Architecture Overview"
workflows:
  - "Initialize a Vault"
  - "Start a Learning Cycle"
tags:
  - "docs/package-map"
  - "architecture/reference"
  - "refactor/active"
  - "layer/domain"
  - "package/learnloop-followup_serve"
---

# `learnloop.followup_serve` package map

> [!info] Generated package map
> This map is generated from live modules and their static imports. Follow module links for source-level facts and canonical concept/workflow links for system behavior.

Up: [[Module Catalog]]

## Responsibility

FG1's leaf: the kill switch, the durable workflow's record, the generation queue's writes and the generated probe's single-use identity, read by the domain packages.

For system intent, use [[Architecture Overview]].

^package-purpose

## Module index

| Module | Purpose | Status | Direct importers | Direct test files |
|---|---|---:|---:|---:|
| [[Reference/Modules/learnloop/followup_serve/__init__|learnloop.followup_serve]] | [[Reference/Modules/learnloop/followup_serve/__init__#^module-purpose|purpose]] | `ACTIVE` | 0 | 0 |
| [[Reference/Modules/learnloop/followup_serve/delayed_access|learnloop.followup_serve.delayed_access]] | [[Reference/Modules/learnloop/followup_serve/delayed_access#^module-purpose|purpose]] | `ACTIVE` | 8 | 2 |
| [[Reference/Modules/learnloop/followup_serve/gates|learnloop.followup_serve.gates]] | [[Reference/Modules/learnloop/followup_serve/gates#^module-purpose|purpose]] | `ACTIVE` | 25 | 10 |
| [[Reference/Modules/learnloop/followup_serve/identity|learnloop.followup_serve.identity]] | [[Reference/Modules/learnloop/followup_serve/identity#^module-purpose|purpose]] | `ACTIVE` | 24 | 27 |
| [[Reference/Modules/learnloop/followup_serve/marks|learnloop.followup_serve.marks]] | [[Reference/Modules/learnloop/followup_serve/marks#^module-purpose|purpose]] | `ACTIVE` | 9 | 2 |
| [[Reference/Modules/learnloop/followup_serve/publish|learnloop.followup_serve.publish]] | [[Reference/Modules/learnloop/followup_serve/publish#^module-purpose|purpose]] | `ACTIVE` | 2 | 1 |
| [[Reference/Modules/learnloop/followup_serve/queue|learnloop.followup_serve.queue]] | [[Reference/Modules/learnloop/followup_serve/queue#^module-purpose|purpose]] | `ACTIVE` | 9 | 4 |
| [[Reference/Modules/learnloop/followup_serve/workflow|learnloop.followup_serve.workflow]] | [[Reference/Modules/learnloop/followup_serve/workflow#^module-purpose|purpose]] | `ACTIVE` | 17 | 36 |

## Cross-package dependencies

### This package imports

- [[Reference/Modules/learnloop/_package|learnloop]] — 5 static module edges
- [[Reference/Modules/learnloop/db/stores/_package|learnloop.db.stores]] — 5 static module edges
- [[Reference/Modules/learnloop/db/_package|learnloop.db]] — 4 static module edges
- [[Reference/Modules/learnloop/vault/_package|learnloop.vault]] — 3 static module edges

### Packages that import this package

- [[Reference/Modules/learnloop/followup_run/_package|learnloop.followup_run]] — 18 static module edges
- [[Reference/Modules/learnloop_sidecar/handlers/_package|learnloop_sidecar.handlers]] — 15 static module edges
- [[Reference/Modules/learnloop/diagnosis/_package|learnloop.diagnosis]] — 11 static module edges
- [[Reference/Modules/learnloop_sidecar/_package|learnloop_sidecar]] — 8 static module edges
- [[Reference/Modules/learnloop/diagnosis/split/_package|learnloop.diagnosis.split]] — 7 static module edges
- [[Reference/Modules/learnloop/scheduling/_package|learnloop.scheduling]] — 7 static module edges
- [[Reference/Modules/learnloop/daily_plan/_package|learnloop.daily_plan]] — 5 static module edges
- [[Reference/Modules/learnloop/teacher/_package|learnloop.teacher]] — 4 static module edges
- [[Reference/Modules/learnloop/attempts/_package|learnloop.attempts]] — 3 static module edges
- [[Reference/Modules/learnloop/_package|learnloop]] — 2 static module edges
- [[Reference/Modules/learnloop/ops/_package|learnloop.ops]] — 2 static module edges
- [[Reference/Modules/learnloop/substrate/_package|learnloop.substrate]] — 2 static module edges
- [[Reference/Modules/learnloop/adaptive_difficulty/_package|learnloop.adaptive_difficulty]] — 1 static module edge
- [[Reference/Modules/learnloop/goals/_package|learnloop.goals]] — 1 static module edge
- [[Reference/Modules/learnloop/router_objective/_package|learnloop.router_objective]] — 1 static module edge
- [[Reference/Modules/learnloop/sim/_package|learnloop.sim]] — 1 static module edge
- [[Reference/Modules/learnloop/tutor/_package|learnloop.tutor]] — 1 static module edge

### Dependency neighborhood

This diagram compresses package-level static imports; edge labels are distinct module-to-module import counts.

```mermaid
flowchart LR
    center["learnloop.followup_serve"]
    n_learnloop_followup_run["learnloop.followup_run"]
    n_learnloop_sidecar_handlers["learnloop_sidecar.handlers"]
    n_learnloop_diagnosis["learnloop.diagnosis"]
    n_learnloop_sidecar["learnloop_sidecar"]
    n_learnloop["learnloop"]
    n_learnloop_diagnosis_split["learnloop.diagnosis.split"]
    n_learnloop_scheduling["learnloop.scheduling"]
    n_learnloop_daily_plan["learnloop.daily_plan"]
    n_learnloop_db_stores["learnloop.db.stores"]
    n_learnloop_db["learnloop.db"]
    n_learnloop_followup_run -->|18| center
    n_learnloop_sidecar_handlers -->|15| center
    n_learnloop_diagnosis -->|11| center
    n_learnloop_sidecar -->|8| center
    n_learnloop -->|2| center
    center -->|5| n_learnloop
    n_learnloop_diagnosis_split -->|7| center
    n_learnloop_scheduling -->|7| center
    n_learnloop_daily_plan -->|5| center
    center -->|5| n_learnloop_db_stores
    center -->|4| n_learnloop_db
```

Interpretation: arrow direction is static import direction and the label is the number of distinct module-to-module edges. It shows coupling pressure, not runtime call frequency or ownership permission.

## Workflow entry points

- [[Initialize a Vault]]
- [[Start a Learning Cycle]]

## Find and filter

Use Obsidian's native search:

```query
path:"Reference/Modules/learnloop/followup_serve" tag:#docs/module
```

To change this package, start with a module's [[#Module index|purpose link]], then follow its callers, tests, and modification guidance. Re-run the generator after source changes.
