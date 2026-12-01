---
title: "adherence_pause_days"
status: "current"
doc_version: "1.0"
architecture_version: "post-refactor"
last_verified: "2026-09-23"
aliases:
  - "state.sqlite adherence_pause_days"
  - "table adherence_pause_days"
table_name: "adherence_pause_days"
table_role: "raw_ledger"
functionality_status: "active"
domain_family: "operations"
introduced_in: "277_wb3_reader_workbench_v3_and_adherence.sql"
generated: true
source_paths:
  - "src/learnloop/db/table_roles.py"
  - "migrations/277_wb3_reader_workbench_v3_and_adherence.sql"
  - "src/learnloop/daily_plan/adherence/pause_days.py"
tags:
  - "learnloop/database/table"
  - "learnloop/database/role/raw-ledger"
  - "learnloop/status/active"
  - "learnloop/domain/operations"
---

# `adherence_pause_days`

> [!info] Active
> The table participates in a current persistence, audit, projection, or workflow contract.

## Why it exists

Gives adherence pause day a stable database identity so maintenance and optional operational work remains inspectable without becoming learner-state authority. It supplies replay-stable input rather than a disposable cache. Rows bind `event_id`, `day`, `action`, making the operational relationship explicit. ^table-purpose

It belongs to the **operations** navigation family. The family context lives in [[Database Catalog#Operations]]. Its persistence behavior follows [[Table Roles#Raw Ledger]].

## Persistence and lifecycle contract

- **Role:** `raw_ledger` — Authoritative replay input or mixed authoritative state. The rebuild umbrella preserves it.
- **Functionality status:** `active`.
- **Introduced by:** `migrations/277_wb3_reader_workbench_v3_and_adherence.sql`.
- **Schema touched by:** `277_wb3_reader_workbench_v3_and_adherence.sql`.
- **Rebuild owner:** none; this table is preserved by the rebuild umbrella.

For the distinction between SQLite state and human-authored vault files, see [[State and Persistence]]. For whole-vault creation and opening behavior, see [[Vault Lifecycle]]. ^table-lifecycle

## Columns

| Column | SQLite type | Required | Default | Key | Operational reading |
|---|---|---:|---|---|---|
| `event_id` | `TEXT` | no | — | PRIMARY KEY | Stored value |
| `day` | `TEXT` | yes | — | — | Stored value |
| `action` | `TEXT` | yes | — | — | Stored value |
| `reason` | `TEXT` | yes | `'rest'` | — | Stored value |
| `note` | `TEXT` | no | — | — | Stored value |
| `created_at` | `TEXT` | yes | — | — | Timestamp (ISO-8601 UTC text) |

## Relationships and access paths

No SQLite foreign key is declared. Identifier-looking columns are application-validated soft references where applicable; this is common for YAML-owned entities and cross-generation compatibility seams.

Indexes and uniqueness:

- `idx_adherence_pause_days_day` on `day`, `created_at`.
- `sqlite_autoindex_adherence_pause_days_1` on `event_id` (unique).

Database triggers:

- `adherence_pause_days_no_delete` — schema-enforced lifecycle or immutability constraint.
- `adherence_pause_days_no_replace` — schema-enforced lifecycle or immutability constraint.
- `adherence_pause_days_no_update` — schema-enforced lifecycle or immutability constraint.

## Who calls it

### Repository access surface

None found by exact static reference scan.

### Direct SQL readers

- `src/learnloop/daily_plan/adherence/pause_days.py`

### Direct SQL writers

- `src/learnloop/daily_plan/adherence/pause_days.py`

### Upstream callers of the repository access surface

None found by exact static reference scan.

> [!note] Static-reference boundary
> These lists are evidence from exact table-name SQL and repository-method calls. Dynamic dispatch and higher-level tests may exercise the table without spelling its name.

## Tests that define behavior

- `tests/test_wb3_adherence_and_practice.py`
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
CREATE TABLE adherence_pause_days (
  event_id TEXT PRIMARY KEY,
  day TEXT NOT NULL,
  action TEXT NOT NULL CHECK (action IN ('pause', 'cancel')),
  reason TEXT NOT NULL DEFAULT 'rest' CHECK (reason IN ('rest', 'travel', 'crunch', 'other')),
  note TEXT,
  created_at TEXT NOT NULL
);
```

## Related notes

- [[Database Catalog#Operations|Sibling tables in this family]]
- [[Table Roles#Raw Ledger|raw_ledger policy]]
- [[Rebuild Ownership]]
- [[State and Persistence]]
- [[Vault Lifecycle]]
