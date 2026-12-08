---
title: "Generated Reference Provenance"
type: "generated-provenance"
status: "current"
version: "2.0.0"
generated: true
generators:
  module_generate.py:
    source_commit: "ece75d704a5288650ec9b2a70f54f7511651ed53"
    source_commit_timestamp: "2026-12-08T05:37:12-05:00"
    uncommitted_inputs: []
  desktop_generate.py:
    source_commit: "ece75d704a5288650ec9b2a70f54f7511651ed53"
    source_commit_timestamp: "2026-12-08T05:37:12-05:00"
    uncommitted_inputs: []
  db_generate_reference.py:
    source_commit: "ece75d704a5288650ec9b2a70f54f7511651ed53"
    source_commit_timestamp: "2026-12-08T05:37:12-05:00"
    uncommitted_inputs:
      - "apps/learnloop-tauri/src/screens/LessonScreen.continue.test.tsx"
      - "apps/learnloop-tauri/src/screens/LessonView.tsx"
      - "apps/learnloop-tauri/src/screens/lessonRecovery.ts"
source_paths:
  - "src"
  - "tests"
  - "scripts"
  - "migrations"
  - "fixtures"
  - "apps/learnloop-tauri"
  - "docs/learnloop-architecture-vault/_scripts"
tags:
  - "docs/generated"
  - "learnloop/reference"
---

# Generated Reference Provenance

Each generator records here the commit its notes were generated from, instead of in each note. It is the newest commit that changed a generator input (listed in `source_paths`) when that generator last ran, so committing a regeneration doesn't move it. A generator rewrites only its own row: running one alone never vouches for another's notes. ^generated-commit

| Generator | Writes | Source commit | Commit timestamp | Inputs since that commit |
|---|---|---|---|---|
| `_scripts/module_generate.py` | Reference/Modules/ (module notes, package maps, Module Catalog) | `ece75d704a5288650ec9b2a70f54f7511651ed53` | `2026-12-08T05:37:12-05:00` | none |
| `_scripts/desktop_generate.py` | Reference/Desktop/ (TypeScript and Rust notes, area maps, Desktop Module Catalog) | `ece75d704a5288650ec9b2a70f54f7511651ed53` | `2026-12-08T05:37:12-05:00` | none |
| `_scripts/db_generate_reference.py` | Reference/Database/Tables/, Reference/Configuration/Fields/, Database Catalog, Configuration Field Catalog | `ece75d704a5288650ec9b2a70f54f7511651ed53` | `2026-12-08T05:37:12-05:00` | 3 changed or untracked path(s), listed below |

> [!warning] `db_generate_reference.py` ran on uncommitted sources
> These inputs differed from its commit. Commit them and regenerate before landing.

- `apps/learnloop-tauri/src/screens/LessonScreen.continue.test.tsx`
- `apps/learnloop-tauri/src/screens/LessonView.tsx`
- `apps/learnloop-tauri/src/screens/lessonRecovery.ts`

`_scripts/generate_all.py` runs all three. A regeneration on a clean tree changes nothing; one after a source change touches only the notes whose facts changed, plus a generator's row here when its recorded commit moves.

Hand-written notes keep their own `source_commit_timestamp`; see [[Documentation Conventions]].
