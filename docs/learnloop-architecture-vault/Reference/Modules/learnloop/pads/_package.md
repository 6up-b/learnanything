---
title: "learnloop.pads — Package Map"
type: "package-map"
status: "current"
refactor_status: "ACTIVE"
version: "1.0.0"
source_paths:
  - "src/learnloop/pads/__init__.py"
  - "src/learnloop/pads/blocks.py"
  - "src/learnloop/pads/carried.py"
  - "src/learnloop/pads/cells.py"
  - "src/learnloop/pads/compare_table.py"
  - "src/learnloop/pads/drain.py"
  - "src/learnloop/pads/emission.py"
  - "src/learnloop/pads/export.py"
  - "src/learnloop/pads/ink.py"
  - "src/learnloop/pads/ink_render.py"
  - "src/learnloop/pads/ink_transcribe.py"
  - "src/learnloop/pads/lenses.py"
  - "src/learnloop/pads/proposals.py"
  - "src/learnloop/pads/quoting.py"
  - "src/learnloop/pads/salience.py"
  - "src/learnloop/pads/speech.py"
  - "src/learnloop/pads/submission.py"
  - "src/learnloop/pads/sync.py"
  - "src/learnloop/pads/veil_marks.py"
generated: true
generated_at: "2026-11-02"
package: "learnloop.pads"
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
  - "package/learnloop-pads"
---

# `learnloop.pads` package map

> [!info] Generated package map
> This map is generated from live modules and their static imports. Follow module links for source-level facts and canonical concept/workflow links for system behavior.

Up: [[Module Catalog]]

## Responsibility

The Reader workbench's scratchpads: pads, their append-only block versions and anchors. The learner's own writing, never evidence; its exits to learner-text gaps and attempts are explicit.

For system intent, use [[Architecture Overview]].

^package-purpose

## Module index

| Module | Purpose | Status | Direct importers | Direct test files |
|---|---|---:|---:|---:|
| [[Reference/Modules/learnloop/pads/__init__|learnloop.pads]] | [[Reference/Modules/learnloop/pads/__init__#^module-purpose|purpose]] | `ACTIVE` | 0 | 0 |
| [[Reference/Modules/learnloop/pads/blocks|learnloop.pads.blocks]] | [[Reference/Modules/learnloop/pads/blocks#^module-purpose|purpose]] | `ACTIVE` | 7 | 5 |
| [[Reference/Modules/learnloop/pads/carried|learnloop.pads.carried]] | [[Reference/Modules/learnloop/pads/carried#^module-purpose|purpose]] | `ACTIVE` | 2 | 2 |
| [[Reference/Modules/learnloop/pads/cells|learnloop.pads.cells]] | [[Reference/Modules/learnloop/pads/cells#^module-purpose|purpose]] | `ACTIVE` | 1 | 0 |
| [[Reference/Modules/learnloop/pads/compare_table|learnloop.pads.compare_table]] | [[Reference/Modules/learnloop/pads/compare_table#^module-purpose|purpose]] | `ACTIVE` | 4 | 2 |
| [[Reference/Modules/learnloop/pads/drain|learnloop.pads.drain]] | [[Reference/Modules/learnloop/pads/drain#^module-purpose|purpose]] | `ACTIVE` | 1 | 1 |
| [[Reference/Modules/learnloop/pads/emission|learnloop.pads.emission]] | [[Reference/Modules/learnloop/pads/emission#^module-purpose|purpose]] | `ACTIVE` | 9 | 8 |
| [[Reference/Modules/learnloop/pads/export|learnloop.pads.export]] | [[Reference/Modules/learnloop/pads/export#^module-purpose|purpose]] | `ACTIVE` | 1 | 1 |
| [[Reference/Modules/learnloop/pads/ink|learnloop.pads.ink]] | [[Reference/Modules/learnloop/pads/ink#^module-purpose|purpose]] | `ACTIVE` | 3 | 7 |
| [[Reference/Modules/learnloop/pads/ink_render|learnloop.pads.ink_render]] | [[Reference/Modules/learnloop/pads/ink_render#^module-purpose|purpose]] | `ACTIVE` | 2 | 1 |
| [[Reference/Modules/learnloop/pads/ink_transcribe|learnloop.pads.ink_transcribe]] | [[Reference/Modules/learnloop/pads/ink_transcribe#^module-purpose|purpose]] | `ACTIVE` | 1 | 4 |
| [[Reference/Modules/learnloop/pads/lenses|learnloop.pads.lenses]] | [[Reference/Modules/learnloop/pads/lenses#^module-purpose|purpose]] | `ACTIVE` | 1 | 1 |
| [[Reference/Modules/learnloop/pads/proposals|learnloop.pads.proposals]] | [[Reference/Modules/learnloop/pads/proposals#^module-purpose|purpose]] | `ACTIVE` | 2 | 2 |
| [[Reference/Modules/learnloop/pads/quoting|learnloop.pads.quoting]] | [[Reference/Modules/learnloop/pads/quoting#^module-purpose|purpose]] | `ACTIVE` | 2 | 1 |
| [[Reference/Modules/learnloop/pads/salience|learnloop.pads.salience]] | [[Reference/Modules/learnloop/pads/salience#^module-purpose|purpose]] | `ACTIVE` | 1 | 1 |
| [[Reference/Modules/learnloop/pads/speech|learnloop.pads.speech]] | [[Reference/Modules/learnloop/pads/speech#^module-purpose|purpose]] | `ACTIVE` | 1 | 1 |
| [[Reference/Modules/learnloop/pads/submission|learnloop.pads.submission]] | [[Reference/Modules/learnloop/pads/submission#^module-purpose|purpose]] | `ACTIVE` | 3 | 1 |
| [[Reference/Modules/learnloop/pads/sync|learnloop.pads.sync]] | [[Reference/Modules/learnloop/pads/sync#^module-purpose|purpose]] | `ACTIVE` | 1 | 1 |
| [[Reference/Modules/learnloop/pads/veil_marks|learnloop.pads.veil_marks]] | [[Reference/Modules/learnloop/pads/veil_marks#^module-purpose|purpose]] | `ACTIVE` | 2 | 0 |

## Cross-package dependencies

### This package imports

- [[Reference/Modules/learnloop/db/stores/_package|learnloop.db.stores]] — 30 static module edges
- [[Reference/Modules/learnloop/_package|learnloop]] — 22 static module edges
- [[Reference/Modules/learnloop/desks/_package|learnloop.desks]] — 9 static module edges
- [[Reference/Modules/learnloop/ai/_package|learnloop.ai]] — 2 static module edges
- [[Reference/Modules/learnloop/content/sources/_package|learnloop.content.sources]] — 2 static module edges
- [[Reference/Modules/learnloop/content/pipeline/_package|learnloop.content.pipeline]] — 1 static module edge
- [[Reference/Modules/learnloop/db/_package|learnloop.db]] — 1 static module edge
- [[Reference/Modules/learnloop/ingest/extractors/_package|learnloop.ingest.extractors]] — 1 static module edge
- [[Reference/Modules/learnloop/passage_union/_package|learnloop.passage_union]] — 1 static module edge

### Packages that import this package

- [[Reference/Modules/learnloop_sidecar/handlers/_package|learnloop_sidecar.handlers]] — 21 static module edges
- [[Reference/Modules/learnloop_sidecar/_package|learnloop_sidecar]] — 4 static module edges

### Dependency neighborhood

This diagram compresses package-level static imports; edge labels are distinct module-to-module import counts.

```mermaid
flowchart LR
    center["learnloop.pads"]
    n_learnloop_db_stores["learnloop.db.stores"]
    n_learnloop["learnloop"]
    n_learnloop_sidecar_handlers["learnloop_sidecar.handlers"]
    n_learnloop_desks["learnloop.desks"]
    n_learnloop_sidecar["learnloop_sidecar"]
    n_learnloop_ai["learnloop.ai"]
    n_learnloop_content_sources["learnloop.content.sources"]
    n_learnloop_content_pipeline["learnloop.content.pipeline"]
    n_learnloop_db["learnloop.db"]
    n_learnloop_ingest_extractors["learnloop.ingest.extractors"]
    center -->|30| n_learnloop_db_stores
    center -->|22| n_learnloop
    n_learnloop_sidecar_handlers -->|21| center
    center -->|9| n_learnloop_desks
    n_learnloop_sidecar -->|4| center
    center -->|2| n_learnloop_ai
    center -->|2| n_learnloop_content_sources
    center -->|1| n_learnloop_content_pipeline
    center -->|1| n_learnloop_db
    center -->|1| n_learnloop_ingest_extractors
```

Interpretation: arrow direction is static import direction and the label is the number of distinct module-to-module edges. It shows coupling pressure, not runtime call frequency or ownership permission.

## Workflow entry points

- [[Initialize a Vault]]
- [[Start a Learning Cycle]]

## Find and filter

Use Obsidian's native search:

```query
path:"Reference/Modules/learnloop/pads" tag:#docs/module
```

To change this package, start with a module's [[#Module index|purpose link]], then follow its callers, tests, and modification guidance. Re-run the generator after source changes.
