---
title: "lesson_delayed_sealed"
status: "current"
doc_version: "1.0"
architecture_version: "post-refactor"
last_verified: "2026-09-23"
aliases:
  - "state.sqlite lesson_delayed_sealed"
  - "table lesson_delayed_sealed"
table_name: "lesson_delayed_sealed"
table_role: "raw_ledger"
functionality_status: "active"
domain_family: "operations"
introduced_in: "279_teacher_te6_delayed_generated.sql"
generated: true
source_paths:
  - "src/learnloop/db/table_roles.py"
  - "migrations/279_teacher_te6_delayed_generated.sql"
  - "src/learnloop/content/authoring/practice_leakage.py"
  - "src/learnloop/db/stores/lesson_delayed_sealed.py"
  - "src/learnloop/db/writer_fence.py"
  - "src/learnloop/followup_run/admission.py"
  - "src/learnloop/followup_run/lesson_delayed.py"
  - "src/learnloop/scheduling/lesson_delayed_serve.py"
  - "src/learnloop/teacher/delayed_generated.py"
tags:
  - "learnloop/database/table"
  - "learnloop/database/role/raw-ledger"
  - "learnloop/status/active"
  - "learnloop/domain/operations"
---

# `lesson_delayed_sealed`

> [!info] Active
> The table participates in a current persistence, audit, projection, or workflow contract.

## Why it exists

Gives lesson delayed sealed a stable database identity so maintenance and optional operational work remains inspectable without becoming learner-state authority. It supplies replay-stable input rather than a disposable cache. Rows bind `item_id`, `lesson_id`, `node_id`, making the operational relationship explicit. ^table-purpose

> [!quote] Migration design note
> 4. lesson_delayed_sealed ----------------------------------------------------

It belongs to the **operations** navigation family. The family context lives in [[Database Catalog#Operations]]. Its persistence behavior follows [[Table Roles#Raw Ledger]].

## Persistence and lifecycle contract

- **Role:** `raw_ledger` — Authoritative replay input or mixed authoritative state. The rebuild umbrella preserves it.
- **Functionality status:** `active`.
- **Introduced by:** `migrations/279_teacher_te6_delayed_generated.sql`.
- **Schema touched by:** `279_teacher_te6_delayed_generated.sql`.
- **Rebuild owner:** none; this table is preserved by the rebuild umbrella.

For the distinction between SQLite state and human-authored vault files, see [[State and Persistence]]. For whole-vault creation and opening behavior, see [[Vault Lifecycle]]. ^table-lifecycle

## Columns

| Column | SQLite type | Required | Default | Key | Operational reading |
|---|---|---:|---|---|---|
| `item_id` | `TEXT` | no | — | PRIMARY KEY | Stored value |
| `lesson_id` | `TEXT` | yes | — | FK → [[Reference/Database/Tables/lessons\|lessons.id]] | Stored value |
| `node_id` | `TEXT` | yes | — | — | Application-validated soft reference |
| `purpose` | `TEXT` | yes | — | — | Stored value |
| `learning_object_id` | `TEXT` | yes | — | — | Application-validated soft reference |
| `surface_family` | `TEXT` | no | — | — | Stored value |
| `item_revision` | `TEXT` | yes | — | — | Stored value |
| `digests_json` | `TEXT` | yes | — | — | JSON-encoded structured payload |
| `sealed_json` | `TEXT` | yes | — | — | JSON-encoded structured payload |
| `algorithm_version` | `TEXT` | yes | — | — | Stored value |
| `created_at` | `TEXT` | yes | — | — | Timestamp (ISO-8601 UTC text) |

## Relationships and access paths

Declared SQLite foreign keys:

- `lesson_id` → [[Reference/Database/Tables/lessons|`lessons.id`]]; on delete `NO ACTION`, on update `NO ACTION`.

Indexes and uniqueness:

- `lesson_delayed_sealed_learning_object` on `learning_object_id`.
- `sqlite_autoindex_lesson_delayed_sealed_2` on `lesson_id`, `node_id`, `purpose` (unique).
- `sqlite_autoindex_lesson_delayed_sealed_1` on `item_id` (unique).

Database triggers:

- `lesson_delayed_sealed_no_delete` — schema-enforced lifecycle or immutability constraint.
- `lesson_delayed_sealed_no_update` — schema-enforced lifecycle or immutability constraint.
- `writer_fence_lesson_delayed_sealed_insert` — schema-enforced lifecycle or immutability constraint.

## Who calls it

### Repository access surface

None found by exact static reference scan.

### Direct SQL readers

None found by exact static reference scan.

### Direct SQL writers

None found by exact static reference scan.

### Upstream callers of the repository access surface

None found by exact static reference scan.

> [!note] Static-reference boundary
> These lists are evidence from exact table-name SQL and repository-method calls. Dynamic dispatch and higher-level tests may exercise the table without spelling its name.

## Tests that define behavior

- `tests/protection_matrix_helpers.py`
- `tests/teacher_te6_helpers.py`
- `tests/teacher_te6_migration_helpers.py`
- `tests/test_architecture.py`
- `tests/test_held_authoring_regressions.py`
- `tests/test_lesson_delayed_sealed_census.py`
- `tests/test_teacher_te6_delayed_check_walk.py`
- `tests/test_teacher_te6_delayed_evidence.py`
- `tests/test_teacher_te6_opaque_metadata.py`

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
CREATE TABLE lesson_delayed_sealed (
  item_id TEXT PRIMARY KEY,
  lesson_id TEXT NOT NULL REFERENCES lessons(id),
  node_id TEXT NOT NULL,
  purpose TEXT NOT NULL CHECK (purpose IN ('retention')),
  learning_object_id TEXT NOT NULL,
  surface_family TEXT,
  item_revision TEXT NOT NULL,
  digests_json TEXT NOT NULL,
  sealed_json TEXT NOT NULL,
  algorithm_version TEXT NOT NULL,
  created_at TEXT NOT NULL,
  UNIQUE (lesson_id, node_id, purpose)
);
```

## Related notes

- [[Database Catalog#Operations|Sibling tables in this family]]
- [[Table Roles#Raw Ledger|raw_ledger policy]]
- [[Rebuild Ownership]]
- [[State and Persistence]]
- [[Vault Lifecycle]]
