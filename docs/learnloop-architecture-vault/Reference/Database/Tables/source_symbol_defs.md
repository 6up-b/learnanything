---
title: "source_symbol_defs"
status: "current"
doc_version: "1.0"
architecture_version: "post-refactor"
last_verified: "2026-09-23"
aliases:
  - "state.sqlite source_symbol_defs"
  - "table source_symbol_defs"
table_name: "source_symbol_defs"
table_role: "receipt"
functionality_status: "active"
domain_family: "sources-and-ingest"
introduced_in: "277_wb3_reader_workbench_v3_and_adherence.sql"
generated: true
source_paths:
  - "src/learnloop/db/table_roles.py"
  - "migrations/277_wb3_reader_workbench_v3_and_adherence.sql"
  - "src/learnloop/reader/formula_dag.py"
  - "src/learnloop_sidecar/handlers/source_flow.py"
tags:
  - "learnloop/database/table"
  - "learnloop/database/role/receipt"
  - "learnloop/status/active"
  - "learnloop/domain/sources-and-ingest"
---

# `source_symbol_defs`

> [!info] Active
> The table participates in a current persistence, audit, projection, or workflow contract.

## Why it exists

Gives source symbol def a stable database identity so canonical-source work can be retried without losing provenance or silently changing its input set. It preserves the decision trail and is never cleared by derived-state rebuilds. Rows bind `def_id`, `extraction_id`, `section_id`, making the operational relationship explicit. ^table-purpose

> [!quote] Migration design note
> 1. Ten new tables -------------------------------------------------------------------------------------------------

It belongs to the **sources and ingest** navigation family. The family context lives in [[Database Catalog#Sources And Ingest]]. Its persistence behavior follows [[Table Roles#Receipt]].

## Persistence and lifecycle contract

- **Role:** `receipt` — Historical audit/decision receipt. It is preserved and never rebuilt.
- **Functionality status:** `active`.
- **Introduced by:** `migrations/277_wb3_reader_workbench_v3_and_adherence.sql`.
- **Schema touched by:** `277_wb3_reader_workbench_v3_and_adherence.sql`.
- **Rebuild owner:** none; this table is preserved by the rebuild umbrella.

For the distinction between SQLite state and human-authored vault files, see [[State and Persistence]]. For whole-vault creation and opening behavior, see [[Vault Lifecycle]]. ^table-lifecycle

## Columns

| Column | SQLite type | Required | Default | Key | Operational reading |
|---|---|---:|---|---|---|
| `def_id` | `TEXT` | no | — | PRIMARY KEY | Stored value |
| `extraction_id` | `TEXT` | yes | — | — | Application-validated soft reference |
| `section_id` | `TEXT` | yes | — | — | Application-validated soft reference |
| `content_hash` | `TEXT` | yes | — | — | Stored value |
| `symbol_latex` | `TEXT` | yes | — | — | Stored value |
| `normalized_key` | `TEXT` | yes | — | — | Stored value |
| `short_gloss` | `TEXT` | yes | — | — | Stored value |
| `convention_note` | `TEXT` | no | — | — | Stored value |
| `defining_span_id` | `TEXT` | yes | — | — | Application-validated soft reference |
| `defining_eq_label` | `TEXT` | no | — | — | Stored value |
| `scope_start_span_id` | `TEXT` | no | — | — | Application-validated soft reference |
| `scope_end_span_id` | `TEXT` | no | — | — | Application-validated soft reference |
| `learning_object_id` | `TEXT` | no | — | — | Application-validated soft reference |
| `judgment_ref` | `TEXT` | no | — | — | Stored value |
| `created_at` | `TEXT` | yes | — | — | Timestamp (ISO-8601 UTC text) |

## Relationships and access paths

No SQLite foreign key is declared. Identifier-looking columns are application-validated soft references where applicable; this is common for YAML-owned entities and cross-generation compatibility seams.

Indexes and uniqueness:

- `idx_source_symbol_defs_key` on `extraction_id`, `normalized_key`.
- `idx_source_symbol_defs_section` on `extraction_id`, `section_id`, `content_hash`.
- `sqlite_autoindex_source_symbol_defs_1` on `def_id` (unique).

Database triggers:

- `source_symbol_defs_no_delete` — schema-enforced lifecycle or immutability constraint.
- `source_symbol_defs_no_replace` — schema-enforced lifecycle or immutability constraint.
- `source_symbol_defs_no_update` — schema-enforced lifecycle or immutability constraint.

## Who calls it

### Repository access surface

None found by exact static reference scan.

### Direct SQL readers

- `src/learnloop/reader/formula_dag.py`

### Direct SQL writers

- `src/learnloop/reader/formula_dag.py`

### Upstream callers of the repository access surface

None found by exact static reference scan.

> [!note] Static-reference boundary
> These lists are evidence from exact table-name SQL and repository-method calls. Dynamic dispatch and higher-level tests may exercise the table without spelling its name.

## Tests that define behavior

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
CREATE TABLE source_symbol_defs (
  def_id TEXT PRIMARY KEY,
  extraction_id TEXT NOT NULL,
  section_id TEXT NOT NULL,
  content_hash TEXT NOT NULL,
  symbol_latex TEXT NOT NULL,
  normalized_key TEXT NOT NULL,
  short_gloss TEXT NOT NULL,
  convention_note TEXT,
  defining_span_id TEXT NOT NULL,
  defining_eq_label TEXT,
  scope_start_span_id TEXT,
  scope_end_span_id TEXT,
  learning_object_id TEXT,
  judgment_ref TEXT,
  created_at TEXT NOT NULL
);
```

## Related notes

- [[Database Catalog#Sources And Ingest|Sibling tables in this family]]
- [[Table Roles#Receipt|receipt policy]]
- [[Rebuild Ownership]]
- [[State and Persistence]]
- [[Vault Lifecycle]]
