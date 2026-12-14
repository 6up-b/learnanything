---
title: "lesson_delayed_checks"
status: "current"
doc_version: "1.0"
architecture_version: "post-refactor"
last_verified: "2026-09-23"
aliases:
  - "state.sqlite lesson_delayed_checks"
  - "table lesson_delayed_checks"
table_name: "lesson_delayed_checks"
table_role: "receipt"
functionality_status: "active"
domain_family: "operations"
introduced_in: "279_teacher_te6_delayed_generated.sql"
generated: true
source_paths:
  - "src/learnloop/db/table_roles.py"
  - "migrations/279_teacher_te6_delayed_generated.sql"
  - "src/learnloop/adaptive_difficulty/column_classes.py"
  - "src/learnloop/adaptive_difficulty/protected_tables.py"
  - "src/learnloop/attempts/check_end_records.py"
  - "src/learnloop/db/stores/assessment_hold.py"
  - "src/learnloop/db/stores/lesson_delayed_sealed.py"
  - "src/learnloop/db/stores/lessons.py"
  - "src/learnloop/db/writer_fence.py"
tags:
  - "learnloop/database/table"
  - "learnloop/database/role/receipt"
  - "learnloop/status/active"
  - "learnloop/domain/operations"
---

# `lesson_delayed_checks`

> [!info] Active
> The table participates in a current persistence, audit, projection, or workflow contract.

## Why it exists

Gives lesson delayed check a stable database identity so maintenance and optional operational work remains inspectable without becoming learner-state authority. It preserves the decision trail and is never cleared by derived-state rebuilds. Rows bind `lesson_id`, `node_id`, `learning_object_id`, making the operational relationship explicit. ^table-purpose

> [!quote] Migration design note
> 3. lesson_delayed_checks ----------------------------------------------------

It belongs to the **operations** navigation family. The family context lives in [[Database Catalog#Operations]]. Its persistence behavior follows [[Table Roles#Receipt]].

## Persistence and lifecycle contract

- **Role:** `receipt` — Historical audit/decision receipt. It is preserved and never rebuilt.
- **Functionality status:** `active`.
- **Introduced by:** `migrations/279_teacher_te6_delayed_generated.sql`.
- **Schema touched by:** `279_teacher_te6_delayed_generated.sql`.
- **Rebuild owner:** none; this table is preserved by the rebuild umbrella.

For the distinction between SQLite state and human-authored vault files, see [[State and Persistence]]. For whole-vault creation and opening behavior, see [[Vault Lifecycle]]. ^table-lifecycle

## Columns

| Column | SQLite type | Required | Default | Key | Operational reading |
|---|---|---:|---|---|---|
| `id` | `TEXT` | no | — | PRIMARY KEY | Stored value |
| `lesson_id` | `TEXT` | yes | — | FK → [[Reference/Database/Tables/lessons\|lessons.id]] | Stored value |
| `node_id` | `TEXT` | yes | — | — | Application-validated soft reference |
| `purpose` | `TEXT` | yes | — | — | Stored value |
| `learning_object_id` | `TEXT` | yes | — | — | Application-validated soft reference |
| `event` | `TEXT` | yes | — | — | Stored value |
| `source` | `TEXT` | yes | — | — | Stored value |
| `item_id` | `TEXT` | no | — | — | Application-validated soft reference |
| `commitment_id` | `TEXT` | no | — | — | Application-validated soft reference |
| `generation_job_id` | `TEXT` | no | — | — | Application-validated soft reference |
| `due` | `TEXT` | no | — | — | Stored value |
| `reason` | `TEXT` | no | — | — | Stored value |
| `detail_json` | `TEXT` | yes | `'{}'` | — | JSON-encoded structured payload |
| `algorithm_version` | `TEXT` | yes | — | — | Stored value |
| `created_at` | `TEXT` | yes | — | — | Timestamp (ISO-8601 UTC text) |

## Relationships and access paths

Declared SQLite foreign keys:

- `lesson_id` → [[Reference/Database/Tables/lessons|`lessons.id`]]; on delete `NO ACTION`, on update `NO ACTION`.

Indexes and uniqueness:

- `lesson_delayed_checks_item` on `item_id`.
- `sqlite_autoindex_lesson_delayed_checks_2` on `lesson_id`, `node_id`, `purpose`, `event` (unique).
- `sqlite_autoindex_lesson_delayed_checks_1` on `id` (unique).

Database triggers:

- `lesson_delayed_checks_no_delete` — schema-enforced lifecycle or immutability constraint.
- `lesson_delayed_checks_no_update` — schema-enforced lifecycle or immutability constraint.
- `writer_fence_lesson_delayed_checks_insert` — schema-enforced lifecycle or immutability constraint.

## Who calls it

### Repository access surface

None found by exact static reference scan.

### Direct SQL readers

- `src/learnloop/attempts/check_end_records.py`
- `src/learnloop/db/stores/assessment_hold.py`
- `src/learnloop/db/stores/lesson_delayed_sealed.py`
- `src/learnloop/db/stores/lessons.py`
- `src/learnloop/teacher/cold_report.py`
- `src/learnloop/teacher/lesson_reply_report.py`

### Direct SQL writers

None found by exact static reference scan.

### Upstream callers of the repository access surface

None found by exact static reference scan.

> [!note] Static-reference boundary
> These lists are evidence from exact table-name SQL and repository-method calls. Dynamic dispatch and higher-level tests may exercise the table without spelling its name.

## Tests that define behavior

- `tests/teacher_te6_migration_helpers.py`
- `tests/test_check_end_records.py`
- `tests/test_lesson_reply_report.py`
- `tests/test_lesson_steps_ls6a_drain.py`
- `tests/test_teacher_te6_delayed_evidence.py`
- `tests/test_teacher_te6_delayed_generated.py`
- `tests/test_teacher_te6_job_handoffs.py`
- `tests/test_teacher_te6_retry_and_exposure.py`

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
CREATE TABLE lesson_delayed_checks (
  id TEXT PRIMARY KEY,
  lesson_id TEXT NOT NULL REFERENCES lessons(id),
  node_id TEXT NOT NULL,
  purpose TEXT NOT NULL CHECK (purpose IN ('retention')),
  learning_object_id TEXT NOT NULL,
  event TEXT NOT NULL CHECK (event IN ('committed', 'admitted', 'ready', 'served', 'missing', 'exposed')),
  -- The draw's result, on every event of the check: 'vault' (the picker's item) or 'generated'.
  source TEXT NOT NULL CHECK (source IN ('vault', 'generated')),
  item_id TEXT,
  commitment_id TEXT,
  generation_job_id TEXT,
  due TEXT,
  reason TEXT,
  detail_json TEXT NOT NULL DEFAULT '{}',
  algorithm_version TEXT NOT NULL,
  created_at TEXT NOT NULL,
  UNIQUE (lesson_id, node_id, purpose, event)
);
```

## Related notes

- [[Database Catalog#Operations|Sibling tables in this family]]
- [[Table Roles#Receipt|receipt policy]]
- [[Rebuild Ownership]]
- [[State and Persistence]]
- [[Vault Lifecycle]]
