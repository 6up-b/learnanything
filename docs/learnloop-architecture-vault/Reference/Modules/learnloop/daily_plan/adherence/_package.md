---
title: "learnloop.daily_plan.adherence — Package Map"
type: "package-map"
status: "current"
refactor_status: "ACTIVE"
version: "1.0.0"
source_paths:
  - "src/learnloop/daily_plan/adherence/__init__.py"
  - "src/learnloop/daily_plan/adherence/ambient.py"
  - "src/learnloop/daily_plan/adherence/cliffhangers.py"
  - "src/learnloop/daily_plan/adherence/deferrals.py"
  - "src/learnloop/daily_plan/adherence/ignition.py"
  - "src/learnloop/daily_plan/adherence/pause_days.py"
  - "src/learnloop/daily_plan/adherence/rings.py"
  - "src/learnloop/daily_plan/adherence/waiting_room.py"
  - "src/learnloop/daily_plan/adherence/wrap_up.py"
generated: true
generated_at: "2026-11-02"
package: "learnloop.daily_plan.adherence"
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
  - "package/learnloop-daily_plan-adherence"
---

# `learnloop.daily_plan.adherence` package map

> [!info] Generated package map
> This map is generated from live modules and their static imports. Follow module links for source-level facts and canonical concept/workflow links for system behavior.

Up: [[Module Catalog]]

## Responsibility

Daily adherence around the plan: the Today launch card and its Ignition step, calm rings, pause days and the streak, cliffhangers, "not right now" deferrals and the wrap-up; display and learner records, never evidence.

For system intent, use [[Architecture Overview]].

^package-purpose

## Module index

| Module | Purpose | Status | Direct importers | Direct test files |
|---|---|---:|---:|---:|
| [[Reference/Modules/learnloop/daily_plan/adherence/__init__|learnloop.daily_plan.adherence]] | [[Reference/Modules/learnloop/daily_plan/adherence/__init__#^module-purpose|purpose]] | `ACTIVE` | 0 | 0 |
| [[Reference/Modules/learnloop/daily_plan/adherence/ambient|learnloop.daily_plan.adherence.ambient]] | [[Reference/Modules/learnloop/daily_plan/adherence/ambient#^module-purpose|purpose]] | `ACTIVE` | 3 | 1 |
| [[Reference/Modules/learnloop/daily_plan/adherence/cliffhangers|learnloop.daily_plan.adherence.cliffhangers]] | [[Reference/Modules/learnloop/daily_plan/adherence/cliffhangers#^module-purpose|purpose]] | `ACTIVE` | 5 | 1 |
| [[Reference/Modules/learnloop/daily_plan/adherence/deferrals|learnloop.daily_plan.adherence.deferrals]] | [[Reference/Modules/learnloop/daily_plan/adherence/deferrals#^module-purpose|purpose]] | `ACTIVE` | 3 | 2 |
| [[Reference/Modules/learnloop/daily_plan/adherence/ignition|learnloop.daily_plan.adherence.ignition]] | [[Reference/Modules/learnloop/daily_plan/adherence/ignition#^module-purpose|purpose]] | `ACTIVE` | 2 | 2 |
| [[Reference/Modules/learnloop/daily_plan/adherence/pause_days|learnloop.daily_plan.adherence.pause_days]] | [[Reference/Modules/learnloop/daily_plan/adherence/pause_days#^module-purpose|purpose]] | `ACTIVE` | 3 | 1 |
| [[Reference/Modules/learnloop/daily_plan/adherence/rings|learnloop.daily_plan.adherence.rings]] | [[Reference/Modules/learnloop/daily_plan/adherence/rings#^module-purpose|purpose]] | `ACTIVE` | 2 | 1 |
| [[Reference/Modules/learnloop/daily_plan/adherence/waiting_room|learnloop.daily_plan.adherence.waiting_room]] | [[Reference/Modules/learnloop/daily_plan/adherence/waiting_room#^module-purpose|purpose]] | `ACTIVE` | 1 | 1 |
| [[Reference/Modules/learnloop/daily_plan/adherence/wrap_up|learnloop.daily_plan.adherence.wrap_up]] | [[Reference/Modules/learnloop/daily_plan/adherence/wrap_up#^module-purpose|purpose]] | `ACTIVE` | 2 | 3 |

## Cross-package dependencies

### This package imports

- [[Reference/Modules/learnloop/_package|learnloop]] — 6 static module edges
- [[Reference/Modules/learnloop/scheduling/_package|learnloop.scheduling]] — 1 static module edge

### Packages that import this package

- [[Reference/Modules/learnloop_sidecar/handlers/_package|learnloop_sidecar.handlers]] — 7 static module edges
- [[Reference/Modules/learnloop/cli/_package|learnloop.cli]] — 1 static module edge
- [[Reference/Modules/learnloop_sidecar/_package|learnloop_sidecar]] — 1 static module edge

### Dependency neighborhood

This diagram compresses package-level static imports; edge labels are distinct module-to-module import counts.

```mermaid
flowchart LR
    center["learnloop.daily_plan.adherence"]
    n_learnloop_sidecar_handlers["learnloop_sidecar.handlers"]
    n_learnloop["learnloop"]
    n_learnloop_cli["learnloop.cli"]
    n_learnloop_scheduling["learnloop.scheduling"]
    n_learnloop_sidecar["learnloop_sidecar"]
    n_learnloop_sidecar_handlers -->|7| center
    center -->|6| n_learnloop
    n_learnloop_cli -->|1| center
    center -->|1| n_learnloop_scheduling
    n_learnloop_sidecar -->|1| center
```

Interpretation: arrow direction is static import direction and the label is the number of distinct module-to-module edges. It shows coupling pressure, not runtime call frequency or ownership permission.

## Workflow entry points

- [[Initialize a Vault]]
- [[Start a Learning Cycle]]

## Find and filter

Use Obsidian's native search:

```query
path:"Reference/Modules/learnloop/daily_plan/adherence" tag:#docs/module
```

To change this package, start with a module's [[#Module index|purpose link]], then follow its callers, tests, and modification guidance. Re-run the generator after source changes.
