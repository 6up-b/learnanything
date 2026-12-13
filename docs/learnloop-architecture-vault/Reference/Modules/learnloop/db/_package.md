---
title: "learnloop.db — Package Map"
type: "package-map"
status: "current"
refactor_status: "ACTIVE"
version: "1.0.0"
source_paths:
  - "src/learnloop/db/__init__.py"
  - "src/learnloop/db/attempt_availability.py"
  - "src/learnloop/db/attempt_lifecycle_inputs.py"
  - "src/learnloop/db/attempt_order.py"
  - "src/learnloop/db/checkpoint.py"
  - "src/learnloop/db/connection.py"
  - "src/learnloop/db/copies.py"
  - "src/learnloop/db/evidence_cutoff.py"
  - "src/learnloop/db/evidence_order.py"
  - "src/learnloop/db/lesson_replies.py"
  - "src/learnloop/db/mastery_seed_inputs.py"
  - "src/learnloop/db/migrate.py"
  - "src/learnloop/db/paid_capture.py"
  - "src/learnloop/db/prediction_target.py"
  - "src/learnloop/db/records.py"
  - "src/learnloop/db/repositories.py"
  - "src/learnloop/db/row_serialization.py"
  - "src/learnloop/db/scopes.py"
  - "src/learnloop/db/storage.py"
  - "src/learnloop/db/table_roles.py"
  - "src/learnloop/db/writer_fence.py"
generated: true
generated_at: "2026-11-02"
package: "learnloop.db"
layer: "infrastructure"
concepts:
  - "State and Persistence"
  - "Architecture Overview"
workflows:
  - "Initialize a Vault"
  - "Inspect Persistent State"
tags:
  - "docs/package-map"
  - "architecture/reference"
  - "refactor/active"
  - "layer/infrastructure"
  - "package/learnloop-db"
---

# `learnloop.db` package map

> [!info] Generated package map
> This map is generated from live modules and their static imports. Follow module links for source-level facts and canonical concept/workflow links for system behavior.

Up: [[Module Catalog]]

## Responsibility

SQLite connections, migrations, repository compatibility, table roles, rebuilds, and persistence infrastructure.

For system intent, use [[State and Persistence]], [[Architecture Overview]].

^package-purpose

## Module index

| Module | Purpose | Status | Direct importers | Direct test files |
|---|---|---:|---:|---:|
| [[Reference/Modules/learnloop/db/__init__|learnloop.db]] | [[Reference/Modules/learnloop/db/__init__#^module-purpose|purpose]] | `ACTIVE` | 0 | 0 |
| [[Reference/Modules/learnloop/db/attempt_availability|learnloop.db.attempt_availability]] | [[Reference/Modules/learnloop/db/attempt_availability#^module-purpose|purpose]] | `ACTIVE` | 16 | 7 |
| [[Reference/Modules/learnloop/db/attempt_lifecycle_inputs|learnloop.db.attempt_lifecycle_inputs]] | [[Reference/Modules/learnloop/db/attempt_lifecycle_inputs#^module-purpose|purpose]] | `ACTIVE` | 3 | 0 |
| [[Reference/Modules/learnloop/db/attempt_order|learnloop.db.attempt_order]] | [[Reference/Modules/learnloop/db/attempt_order#^module-purpose|purpose]] | `ACTIVE` | 13 | 4 |
| [[Reference/Modules/learnloop/db/checkpoint|learnloop.db.checkpoint]] | [[Reference/Modules/learnloop/db/checkpoint#^module-purpose|purpose]] | `ACTIVE` | 3 | 2 |
| [[Reference/Modules/learnloop/db/connection|learnloop.db.connection]] | [[Reference/Modules/learnloop/db/connection#^module-purpose|purpose]] | `ACTIVE` | 201 | 309 |
| [[Reference/Modules/learnloop/db/copies|learnloop.db.copies]] | [[Reference/Modules/learnloop/db/copies#^module-purpose|purpose]] | `ACTIVE` | 10 | 62 |
| [[Reference/Modules/learnloop/db/evidence_cutoff|learnloop.db.evidence_cutoff]] | [[Reference/Modules/learnloop/db/evidence_cutoff#^module-purpose|purpose]] | `ACTIVE` | 17 | 8 |
| [[Reference/Modules/learnloop/db/evidence_order|learnloop.db.evidence_order]] | [[Reference/Modules/learnloop/db/evidence_order#^module-purpose|purpose]] | `ACTIVE` | 8 | 4 |
| [[Reference/Modules/learnloop/db/lesson_replies|learnloop.db.lesson_replies]] | [[Reference/Modules/learnloop/db/lesson_replies#^module-purpose|purpose]] | `ACTIVE` | 4 | 2 |
| [[Reference/Modules/learnloop/db/mastery_seed_inputs|learnloop.db.mastery_seed_inputs]] | [[Reference/Modules/learnloop/db/mastery_seed_inputs#^module-purpose|purpose]] | `ACTIVE` | 5 | 0 |
| [[Reference/Modules/learnloop/db/migrate|learnloop.db.migrate]] | [[Reference/Modules/learnloop/db/migrate#^module-purpose|purpose]] | `ACTIVE` | 10 | 123 |
| [[Reference/Modules/learnloop/db/paid_capture|learnloop.db.paid_capture]] | [[Reference/Modules/learnloop/db/paid_capture#^module-purpose|purpose]] | `ACTIVE` | 3 | 0 |
| [[Reference/Modules/learnloop/db/prediction_target|learnloop.db.prediction_target]] | [[Reference/Modules/learnloop/db/prediction_target#^module-purpose|purpose]] | `ACTIVE` | 3 | 3 |
| [[Reference/Modules/learnloop/db/records|learnloop.db.records]] | [[Reference/Modules/learnloop/db/records#^module-purpose|purpose]] | `ACTIVE` | 16 | 0 |
| [[Reference/Modules/learnloop/db/repositories|learnloop.db.repositories]] | [[Reference/Modules/learnloop/db/repositories#^module-purpose|purpose]] | `ACTIVE` | 426 | 825 |
| [[Reference/Modules/learnloop/db/row_serialization|learnloop.db.row_serialization]] | [[Reference/Modules/learnloop/db/row_serialization#^module-purpose|purpose]] | `ACTIVE` | 18 | 0 |
| [[Reference/Modules/learnloop/db/scopes|learnloop.db.scopes]] | [[Reference/Modules/learnloop/db/scopes#^module-purpose|purpose]] | `ACTIVE` | 17 | 7 |
| [[Reference/Modules/learnloop/db/storage|learnloop.db.storage]] | [[Reference/Modules/learnloop/db/storage#^module-purpose|purpose]] | `ACTIVE` | 1 | 6 |
| [[Reference/Modules/learnloop/db/table_roles|learnloop.db.table_roles]] | [[Reference/Modules/learnloop/db/table_roles#^module-purpose|purpose]] | `ACTIVE` | 7 | 101 |
| [[Reference/Modules/learnloop/db/writer_fence|learnloop.db.writer_fence]] | [[Reference/Modules/learnloop/db/writer_fence#^module-purpose|purpose]] | `ACTIVE` | 29 | 19 |

## Child package maps

- [[Reference/Modules/learnloop/db/stores/_package|learnloop.db.stores]] — Table-family persistence owners extracted from the repository facade.

## Cross-package dependencies

### This package imports

- [[Reference/Modules/learnloop/db/stores/_package|learnloop.db.stores]] — 28 static module edges
- [[Reference/Modules/learnloop/_package|learnloop]] — 12 static module edges

### Packages that import this package

- [[Reference/Modules/learnloop/source_retrieval/_package|learnloop.source_retrieval]] — 71 static module edges
- [[Reference/Modules/learnloop/diagnosis/_package|learnloop.diagnosis]] — 59 static module edges
- [[Reference/Modules/learnloop/db/stores/_package|learnloop.db.stores]] — 48 static module edges
- [[Reference/Modules/learnloop_sidecar/handlers/_package|learnloop_sidecar.handlers]] — 31 static module edges
- [[Reference/Modules/learnloop/attempts/_package|learnloop.attempts]] — 30 static module edges
- [[Reference/Modules/learnloop/adaptive_difficulty/_package|learnloop.adaptive_difficulty]] — 29 static module edges
- [[Reference/Modules/learnloop/substrate/_package|learnloop.substrate]] — 29 static module edges
- [[Reference/Modules/learnloop/cli/_package|learnloop.cli]] — 28 static module edges
- [[Reference/Modules/learnloop/learner/_package|learnloop.learner]] — 28 static module edges
- [[Reference/Modules/learnloop/scheduling/_package|learnloop.scheduling]] — 26 static module edges
- [[Reference/Modules/learnloop/instructional/_package|learnloop.instructional]] — 25 static module edges
- [[Reference/Modules/learnloop/figures/_package|learnloop.figures]] — 23 static module edges
- [[Reference/Modules/learnloop/ops/_package|learnloop.ops]] — 22 static module edges
- [[Reference/Modules/learnloop/reader/_package|learnloop.reader]] — 20 static module edges
- [[Reference/Modules/learnloop/curriculum/_package|learnloop.curriculum]] — 17 static module edges
- [[Reference/Modules/learnloop/diagnosis/split/_package|learnloop.diagnosis.split]] — 17 static module edges
- [[Reference/Modules/learnloop/diagnosis/text_gaps/_package|learnloop.diagnosis.text_gaps]] — 17 static module edges
- [[Reference/Modules/learnloop/goals/_package|learnloop.goals]] — 17 static module edges
- [[Reference/Modules/learnloop/practice_index/_package|learnloop.practice_index]] — 17 static module edges
- [[Reference/Modules/learnloop/daily_plan/_package|learnloop.daily_plan]] — 14 static module edges
- [[Reference/Modules/learnloop/content/synthesis/_package|learnloop.content.synthesis]] — 13 static module edges
- [[Reference/Modules/learnloop/hints/_package|learnloop.hints]] — 13 static module edges
- [[Reference/Modules/learnloop/content/authoring/_package|learnloop.content.authoring]] — 12 static module edges
- [[Reference/Modules/learnloop/content/pipeline/_package|learnloop.content.pipeline]] — 12 static module edges
- [[Reference/Modules/learnloop_sidecar/_package|learnloop_sidecar]] — 12 static module edges
- [[Reference/Modules/learnloop/content/proposals/_package|learnloop.content.proposals]] — 11 static module edges
- [[Reference/Modules/learnloop/diagnosis/recurrence/_package|learnloop.diagnosis.recurrence]] — 11 static module edges
- [[Reference/Modules/learnloop/followup_run/_package|learnloop.followup_run]] — 11 static module edges
- [[Reference/Modules/learnloop/workbench/_package|learnloop.workbench]] — 11 static module edges
- [[Reference/Modules/learnloop/diagnosis/offline_review/_package|learnloop.diagnosis.offline_review]] — 10 static module edges
- [[Reference/Modules/learnloop/_package|learnloop]] — 9 static module edges
- [[Reference/Modules/learnloop/content/sources/_package|learnloop.content.sources]] — 8 static module edges
- [[Reference/Modules/learnloop/teacher/_package|learnloop.teacher]] — 8 static module edges
- [[Reference/Modules/learnloop/tutor/_package|learnloop.tutor]] — 8 static module edges
- [[Reference/Modules/learnloop/experiments/contextual_embeddings/_package|learnloop.experiments.contextual_embeddings]] — 7 static module edges
- [[Reference/Modules/learnloop/remote/_package|learnloop.remote]] — 7 static module edges
- [[Reference/Modules/learnloop/vault/_package|learnloop.vault]] — 7 static module edges
- [[Reference/Modules/learnloop/ops/contamination/_package|learnloop.ops.contamination]] — 6 static module edges
- [[Reference/Modules/learnloop/capture/_package|learnloop.capture]] — 5 static module edges
- [[Reference/Modules/learnloop/router_objective/_package|learnloop.router_objective]] — 5 static module edges
- [[Reference/Modules/learnloop/sim/_package|learnloop.sim]] — 5 static module edges
- [[Reference/Modules/learnloop/companion/_package|learnloop.companion]] — 4 static module edges
- [[Reference/Modules/learnloop/followup_serve/_package|learnloop.followup_serve]] — 4 static module edges
- [[Reference/Modules/learnloop/placement/_package|learnloop.placement]] — 4 static module edges
- [[Reference/Modules/learnloop/ai/_package|learnloop.ai]] — 3 static module edges
- [[Reference/Modules/learnloop/evsi_calibration/_package|learnloop.evsi_calibration]] — 3 static module edges
- [[Reference/Modules/learnloop/field/_package|learnloop.field]] — 3 static module edges
- [[Reference/Modules/learnloop/params/_package|learnloop.params]] — 3 static module edges
- [[Reference/Modules/learnloop/content/facet_identity/_package|learnloop.content.facet_identity]] — 2 static module edges
- [[Reference/Modules/learnloop/projects/_package|learnloop.projects]] — 2 static module edges
- [[Reference/Modules/learnloop/data_capture/_package|learnloop.data_capture]] — 1 static module edge
- [[Reference/Modules/learnloop/experiments/contextual_embeddings/e1/_package|learnloop.experiments.contextual_embeddings.e1]] — 1 static module edge
- [[Reference/Modules/learnloop/local_embeddings/_package|learnloop.local_embeddings]] — 1 static module edge
- [[Reference/Modules/learnloop/pads/_package|learnloop.pads]] — 1 static module edge
- [[Reference/Modules/learnloop/passage_union/_package|learnloop.passage_union]] — 1 static module edge
- [[Reference/Modules/learnloop/scheduling/intent/_package|learnloop.scheduling.intent]] — 1 static module edge
- [[Reference/Modules/learnloop/substrate/compat/_package|learnloop.substrate.compat]] — 1 static module edge
- [[Reference/Modules/learnloop/tui/_package|learnloop.tui]] — 1 static module edge
- [[Reference/Modules/learnloop/why/_package|learnloop.why]] — 1 static module edge

### Dependency neighborhood

This diagram compresses package-level static imports; edge labels are distinct module-to-module import counts.

```mermaid
flowchart LR
    center["learnloop.db"]
    n_learnloop_db_stores["learnloop.db.stores"]
    n_learnloop_source_retrieval["learnloop.source_retrieval"]
    n_learnloop_diagnosis["learnloop.diagnosis"]
    n_learnloop_sidecar_handlers["learnloop_sidecar.handlers"]
    n_learnloop_attempts["learnloop.attempts"]
    n_learnloop_adaptive_difficulty["learnloop.adaptive_difficulty"]
    n_learnloop_substrate["learnloop.substrate"]
    n_learnloop_cli["learnloop.cli"]
    n_learnloop_learner["learnloop.learner"]
    n_learnloop_scheduling["learnloop.scheduling"]
    n_learnloop_db_stores -->|48| center
    center -->|28| n_learnloop_db_stores
    n_learnloop_source_retrieval -->|71| center
    n_learnloop_diagnosis -->|59| center
    n_learnloop_sidecar_handlers -->|31| center
    n_learnloop_attempts -->|30| center
    n_learnloop_adaptive_difficulty -->|29| center
    n_learnloop_substrate -->|29| center
    n_learnloop_cli -->|28| center
    n_learnloop_learner -->|28| center
    n_learnloop_scheduling -->|26| center
```

Interpretation: arrow direction is static import direction and the label is the number of distinct module-to-module edges. It shows coupling pressure, not runtime call frequency or ownership permission.

## Workflow entry points

- [[Initialize a Vault]]
- [[Inspect Persistent State]]

## Find and filter

Use Obsidian's native search:

```query
path:"Reference/Modules/learnloop/db" tag:#docs/module
```

To change this package, start with a module's [[#Module index|purpose link]], then follow its callers, tests, and modification guidance. Re-run the generator after source changes.
