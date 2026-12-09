---
title: "learnloop.tui.screens — Package Map"
type: "package-map"
status: "current"
refactor_status: "ACTIVE"
version: "1.0.0"
source_paths:
  - "src/learnloop/tui/screens/__init__.py"
  - "src/learnloop/tui/screens/feedback.py"
  - "src/learnloop/tui/screens/practice.py"
  - "src/learnloop/tui/screens/start.py"
  - "src/learnloop/tui/screens/today.py"
generated: true
generated_at: "2026-11-02"
package: "learnloop.tui.screens"
layer: "adapter"
concepts:
  - "Architecture Overview"
workflows:
  - "Start a Learning Cycle"
  - "Inspect Persistent State"
tags:
  - "docs/package-map"
  - "architecture/reference"
  - "refactor/active"
  - "layer/adapter"
  - "package/learnloop-tui-screens"
---

# `learnloop.tui.screens` package map

> [!info] Generated package map
> This map is generated from live modules and their static imports. Follow module links for source-level facts and canonical concept/workflow links for system behavior.

Up: [[Module Catalog]]

## Responsibility

Individual Textual user-interface screens.

For system intent, use [[Architecture Overview]].

^package-purpose

## Module index

| Module | Purpose | Status | Direct importers | Direct test files |
|---|---|---:|---:|---:|
| [[Reference/Modules/learnloop/tui/screens/__init__|learnloop.tui.screens]] | [[Reference/Modules/learnloop/tui/screens/__init__#^module-purpose|purpose]] | `ACTIVE` | 0 | 1 |
| [[Reference/Modules/learnloop/tui/screens/feedback|learnloop.tui.screens.feedback]] | [[Reference/Modules/learnloop/tui/screens/feedback#^module-purpose|purpose]] | `ACTIVE` | 1 | 10 |
| [[Reference/Modules/learnloop/tui/screens/practice|learnloop.tui.screens.practice]] | [[Reference/Modules/learnloop/tui/screens/practice#^module-purpose|purpose]] | `ACTIVE` | 1 | 10 |
| [[Reference/Modules/learnloop/tui/screens/start|learnloop.tui.screens.start]] | [[Reference/Modules/learnloop/tui/screens/start#^module-purpose|purpose]] | `ACTIVE` | 1 | 4 |
| [[Reference/Modules/learnloop/tui/screens/today|learnloop.tui.screens.today]] | [[Reference/Modules/learnloop/tui/screens/today#^module-purpose|purpose]] | `ACTIVE` | 2 | 5 |

## Cross-package dependencies

### This package imports

- [[Reference/Modules/learnloop/tui/_package|learnloop.tui]] — 9 static module edges
- [[Reference/Modules/learnloop/attempts/_package|learnloop.attempts]] — 8 static module edges
- [[Reference/Modules/learnloop/diagnosis/_package|learnloop.diagnosis]] — 5 static module edges
- [[Reference/Modules/learnloop/scheduling/_package|learnloop.scheduling]] — 5 static module edges
- [[Reference/Modules/learnloop/learner/_package|learnloop.learner]] — 3 static module edges
- [[Reference/Modules/learnloop/_package|learnloop]] — 2 static module edges
- [[Reference/Modules/learnloop/ai/_package|learnloop.ai]] — 2 static module edges
- [[Reference/Modules/learnloop/vault/_package|learnloop.vault]] — 2 static module edges
- [[Reference/Modules/learnloop/config/_package|learnloop.config]] — 1 static module edge
- [[Reference/Modules/learnloop/content/sources/_package|learnloop.content.sources]] — 1 static module edge
- [[Reference/Modules/learnloop/diagnosis/split/_package|learnloop.diagnosis.split]] — 1 static module edge
- [[Reference/Modules/learnloop/placement/_package|learnloop.placement]] — 1 static module edge
- [[Reference/Modules/learnloop/substrate/_package|learnloop.substrate]] — 1 static module edge

### Packages that import this package

- [[Reference/Modules/learnloop/tui/_package|learnloop.tui]] — 1 static module edge

### Dependency neighborhood

This diagram compresses package-level static imports; edge labels are distinct module-to-module import counts.

```mermaid
flowchart LR
    center["learnloop.tui.screens"]
    n_learnloop_tui["learnloop.tui"]
    n_learnloop_attempts["learnloop.attempts"]
    n_learnloop_diagnosis["learnloop.diagnosis"]
    n_learnloop_scheduling["learnloop.scheduling"]
    n_learnloop_learner["learnloop.learner"]
    n_learnloop["learnloop"]
    n_learnloop_ai["learnloop.ai"]
    n_learnloop_vault["learnloop.vault"]
    n_learnloop_config["learnloop.config"]
    n_learnloop_content_sources["learnloop.content.sources"]
    n_learnloop_tui -->|1| center
    center -->|9| n_learnloop_tui
    center -->|8| n_learnloop_attempts
    center -->|5| n_learnloop_diagnosis
    center -->|5| n_learnloop_scheduling
    center -->|3| n_learnloop_learner
    center -->|2| n_learnloop
    center -->|2| n_learnloop_ai
    center -->|2| n_learnloop_vault
    center -->|1| n_learnloop_config
    center -->|1| n_learnloop_content_sources
```

Interpretation: arrow direction is static import direction and the label is the number of distinct module-to-module edges. It shows coupling pressure, not runtime call frequency or ownership permission.

## Workflow entry points

- [[Start a Learning Cycle]]
- [[Inspect Persistent State]]

## Find and filter

Use Obsidian's native search:

```query
path:"Reference/Modules/learnloop/tui/screens" tag:#docs/module
```

To change this package, start with a module's [[#Module index|purpose link]], then follow its callers, tests, and modification guidance. Re-run the generator after source changes.
