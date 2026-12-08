---
title: "reading_path_section_passes"
status: "current"
doc_version: "1.0"
architecture_version: "post-refactor"
last_verified: "2026-09-23"
aliases:
  - "state.sqlite reading_path_section_passes"
  - "table reading_path_section_passes"
table_name: "reading_path_section_passes"
table_role: "workflow"
functionality_status: "active"
domain_family: "operations"
introduced_in: "277_wb3_reader_workbench_v3_and_adherence.sql"
generated: true
source_paths:
  - "src/learnloop/db/table_roles.py"
  - "migrations/277_wb3_reader_workbench_v3_and_adherence.sql"
  - "src/learnloop/curriculum/path_v3.py"
  - "src/learnloop/daily_plan/adherence/rings.py"
  - "src/learnloop/reader/flow_scaffolds.py"
tags:
  - "learnloop/database/table"
  - "learnloop/database/role/workflow"
  - "learnloop/status/active"
  - "learnloop/domain/operations"
---

# `reading_path_section_passes`

> [!info] Active
> The table participates in a current persistence, audit, projection, or workflow contract.

## Why it exists

Gives reading path section passe a stable database identity so maintenance and optional operational work remains inspectable without becoming learner-state authority. It lets interrupted or asynchronous work resume without pretending in-flight state is historical evidence. Rows bind `pass_id`, `extraction_id`, `section_id`, making the operational relationship explicit. ^table-purpose

It belongs to the **operations** navigation family. The family context lives in [[Database Catalog#Operations]]. Its persistence behavior follows [[Table Roles#Workflow]].

## Persistence and lifecycle contract

- **Role:** `workflow` — Mutable queue, session, lease, or other in-flight workflow state. It is preserved across rebuilds.
- **Functionality status:** `active`.
- **Introduced by:** `migrations/277_wb3_reader_workbench_v3_and_adherence.sql`.
- **Schema touched by:** `277_wb3_reader_workbench_v3_and_adherence.sql`.
- **Rebuild owner:** none; this table is preserved by the rebuild umbrella.

For the distinction between SQLite state and human-authored vault files, see [[State and Persistence]]. For whole-vault creation and opening behavior, see [[Vault Lifecycle]]. ^table-lifecycle

## Columns

| Column | SQLite type | Required | Default | Key | Operational reading |
|---|---|---:|---|---|---|
| `pass_id` | `TEXT` | no | — | PRIMARY KEY | Stored value |
| `extraction_id` | `TEXT` | yes | — | — | Application-validated soft reference |
| `section_id` | `TEXT` | yes | — | — | Application-validated soft reference |
| `goal_id` | `TEXT` | no | — | — | Application-validated soft reference |
| `pass_number` | `INTEGER` | yes | `1` | — | Stored value |
| `pre_questions_json` | `TEXT` | no | — | — | JSON-encoded structured payload |
| `completed_at` | `TEXT` | no | — | — | Timestamp (ISO-8601 UTC text) |
| `next_pass_eligible_at` | `TEXT` | no | — | — | Timestamp (ISO-8601 UTC text) |
| `created_at` | `TEXT` | yes | — | — | Timestamp (ISO-8601 UTC text) |
| `updated_at` | `TEXT` | yes | — | — | Timestamp (ISO-8601 UTC text) |

## Relationships and access paths

No SQLite foreign key is declared. Identifier-looking columns are application-validated soft references where applicable; this is common for YAML-owned entities and cross-generation compatibility seams.

Indexes and uniqueness:

- `idx_reading_path_section_passes_section` on `extraction_id`, `section_id`, `pass_number`.
- `sqlite_autoindex_reading_path_section_passes_1` on `pass_id` (unique).

## Who calls it

### Repository access surface

None found by exact static reference scan.

### Direct SQL readers

- `src/learnloop/curriculum/path_v3.py`
- `src/learnloop/daily_plan/adherence/rings.py`
- `src/learnloop/reader/flow_scaffolds.py`

### Direct SQL writers

- `src/learnloop/curriculum/path_v3.py`

### Upstream callers of the repository access surface

None found by exact static reference scan.

> [!note] Static-reference boundary
> These lists are evidence from exact table-name SQL and repository-method calls. Dynamic dispatch and higher-level tests may exercise the table without spelling its name.

## Tests that define behavior

- `tests/test_daily_rings_reading_synthesis.py`
- `tests/wb3_migration_helpers.py`

Always include `tests/test_migrations.py` and `tests/test_table_roles.py` when changing its schema or role. DERIVED-table changes also require `tests/test_rebuild_orchestrator.py` and `tests/test_shadow_rebuild.py`.

## Extension and modification guidance

1. Put schema evolution in a new numbered file under `migrations/`; never edit the meaning of an already-applied migration for existing vaults.
2. Update `src/learnloop/db/table_roles.py` in the same change. A new table without a role fails the migration-head registry test.
3. Keep SQL access at the repository/store boundary; put policy in the domain callers listed above.
4. Preserve append-only triggers and historical rows. Do not infer that an empty fixture table is safe to drop.

## Live schema DDL

> [!tip] Why keep the DDL here?
> It captures CHECK constraints and defaults that a column summary can hide. The migration files remain authoritative.

```sql
CREATE TABLE reading_path_section_passes (
  pass_id TEXT PRIMARY KEY,
  extraction_id TEXT NOT NULL,
  section_id TEXT NOT NULL,
  goal_id TEXT,
  pass_number INTEGER NOT NULL DEFAULT 1 CHECK (pass_number >= 1),
  pre_questions_json TEXT,
  completed_at TEXT,
  next_pass_eligible_at TEXT,
  created_at TEXT NOT NULL,
  updated_at TEXT NOT NULL
);
```

## Related notes

- [[Database Catalog#Operations|Sibling tables in this family]]
- [[Table Roles#Workflow|workflow policy]]
- [[Rebuild Ownership]]
- [[State and Persistence]]
- [[Vault Lifecycle]]
