---
title: "learnloop.intent — Package Map"
type: "package-map"
status: "current"
refactor_status: "ACTIVE"
version: "1.0.0"
source_paths:
  - "src/learnloop/intent/__init__.py"
  - "src/learnloop/intent/check_view.py"
  - "src/learnloop/intent/checks.py"
  - "src/learnloop/intent/control.py"
  - "src/learnloop/intent/deadline.py"
  - "src/learnloop/intent/inline_administration.py"
  - "src/learnloop/intent/inline_checks.py"
  - "src/learnloop/intent/report.py"
generated: true
generated_at: "2026-11-02"
package: "learnloop.intent"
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
  - "package/learnloop-intent"
---

# `learnloop.intent` package map

> [!info] Generated package map
> This map is generated from live modules and their static imports. Follow module links for source-level facts and canonical concept/workflow links for system behavior.

Up: [[Module Catalog]]

## Responsibility

The single intent control: commitments carrying intent, optional deadlines and settled checks.

For system intent, use [[Architecture Overview]].

^package-purpose

## Module index

| Module | Purpose | Status | Direct importers | Direct test files |
|---|---|---:|---:|---:|
| [[Reference/Modules/learnloop/intent/__init__|learnloop.intent]] | [[Reference/Modules/learnloop/intent/__init__#^module-purpose|purpose]] | `ACTIVE` | 0 | 0 |
| [[Reference/Modules/learnloop/intent/check_view|learnloop.intent.check_view]] | [[Reference/Modules/learnloop/intent/check_view#^module-purpose|purpose]] | `ACTIVE` | 2 | 2 |
| [[Reference/Modules/learnloop/intent/checks|learnloop.intent.checks]] | [[Reference/Modules/learnloop/intent/checks#^module-purpose|purpose]] | `ACTIVE` | 8 | 16 |
| [[Reference/Modules/learnloop/intent/control|learnloop.intent.control]] | [[Reference/Modules/learnloop/intent/control#^module-purpose|purpose]] | `ACTIVE` | 4 | 15 |
| [[Reference/Modules/learnloop/intent/deadline|learnloop.intent.deadline]] | [[Reference/Modules/learnloop/intent/deadline#^module-purpose|purpose]] | `ACTIVE` | 1 | 3 |
| [[Reference/Modules/learnloop/intent/inline_administration|learnloop.intent.inline_administration]] | [[Reference/Modules/learnloop/intent/inline_administration#^module-purpose|purpose]] | `ACTIVE` | 2 | 3 |
| [[Reference/Modules/learnloop/intent/inline_checks|learnloop.intent.inline_checks]] | [[Reference/Modules/learnloop/intent/inline_checks#^module-purpose|purpose]] | `ACTIVE` | 4 | 4 |
| [[Reference/Modules/learnloop/intent/report|learnloop.intent.report]] | [[Reference/Modules/learnloop/intent/report#^module-purpose|purpose]] | `ACTIVE` | 1 | 1 |

## Cross-package dependencies

### This package imports

- [[Reference/Modules/learnloop/_package|learnloop]] — 13 static module edges
- [[Reference/Modules/learnloop/scheduling/intent/_package|learnloop.scheduling.intent]] — 13 static module edges
- [[Reference/Modules/learnloop/curriculum/_package|learnloop.curriculum]] — 4 static module edges
- [[Reference/Modules/learnloop/db/stores/_package|learnloop.db.stores]] — 4 static module edges
- [[Reference/Modules/learnloop/vault/_package|learnloop.vault]] — 3 static module edges
- [[Reference/Modules/learnloop/attempts/_package|learnloop.attempts]] — 1 static module edge
- [[Reference/Modules/learnloop/learner/_package|learnloop.learner]] — 1 static module edge
- [[Reference/Modules/learnloop/reader/_package|learnloop.reader]] — 1 static module edge
- [[Reference/Modules/learnloop/scheduling/_package|learnloop.scheduling]] — 1 static module edge
- [[Reference/Modules/learnloop/tutor/_package|learnloop.tutor]] — 1 static module edge

### Packages that import this package

- [[Reference/Modules/learnloop_sidecar/handlers/_package|learnloop_sidecar.handlers]] — 11 static module edges
- [[Reference/Modules/learnloop_sidecar/_package|learnloop_sidecar]] — 3 static module edges
- [[Reference/Modules/learnloop/cli/_package|learnloop.cli]] — 1 static module edge
- [[Reference/Modules/learnloop/daily_plan/_package|learnloop.daily_plan]] — 1 static module edge
- [[Reference/Modules/learnloop/source_retrieval/_package|learnloop.source_retrieval]] — 1 static module edge

### Dependency neighborhood

This diagram compresses package-level static imports; edge labels are distinct module-to-module import counts.

```mermaid
flowchart LR
    center["learnloop.intent"]
    n_learnloop["learnloop"]
    n_learnloop_scheduling_intent["learnloop.scheduling.intent"]
    n_learnloop_sidecar_handlers["learnloop_sidecar.handlers"]
    n_learnloop_curriculum["learnloop.curriculum"]
    n_learnloop_db_stores["learnloop.db.stores"]
    n_learnloop_vault["learnloop.vault"]
    n_learnloop_sidecar["learnloop_sidecar"]
    n_learnloop_attempts["learnloop.attempts"]
    n_learnloop_cli["learnloop.cli"]
    n_learnloop_daily_plan["learnloop.daily_plan"]
    center -->|13| n_learnloop
    center -->|13| n_learnloop_scheduling_intent
    n_learnloop_sidecar_handlers -->|11| center
    center -->|4| n_learnloop_curriculum
    center -->|4| n_learnloop_db_stores
    center -->|3| n_learnloop_vault
    n_learnloop_sidecar -->|3| center
    center -->|1| n_learnloop_attempts
    n_learnloop_cli -->|1| center
    n_learnloop_daily_plan -->|1| center
```

Interpretation: arrow direction is static import direction and the label is the number of distinct module-to-module edges. It shows coupling pressure, not runtime call frequency or ownership permission.

## Workflow entry points

- [[Initialize a Vault]]
- [[Start a Learning Cycle]]

## Find and filter

Use Obsidian's native search:

```query
path:"Reference/Modules/learnloop/intent" tag:#docs/module
```

To change this package, start with a module's [[#Module index|purpose link]], then follow its callers, tests, and modification guidance. Re-run the generator after source changes.
