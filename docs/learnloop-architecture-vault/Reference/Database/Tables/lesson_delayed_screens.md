---
title: "lesson_delayed_screens"
status: "current"
doc_version: "1.0"
architecture_version: "post-refactor"
last_verified: "2026-09-23"
aliases:
  - "state.sqlite lesson_delayed_screens"
  - "table lesson_delayed_screens"
table_name: "lesson_delayed_screens"
table_role: "receipt"
functionality_status: "active"
domain_family: "operations"
introduced_in: "282_lesson_partial_receipts.sql"
generated: true
source_paths:
  - "src/learnloop/db/table_roles.py"
  - "migrations/282_lesson_partial_receipts.sql"
  - "src/learnloop/adaptive_difficulty/column_classes.py"
  - "src/learnloop/adaptive_difficulty/protected_tables.py"
  - "src/learnloop/db/stores/lessons.py"
  - "src/learnloop/db/writer_fence.py"
  - "src/learnloop/scheduling/lesson_delayed_serve.py"
  - "src/learnloop/teacher/delayed_generated.py"
tags:
  - "learnloop/database/table"
  - "learnloop/database/role/receipt"
  - "learnloop/status/active"
  - "learnloop/domain/operations"
---

# `lesson_delayed_screens`

> [!info] Active
> The table participates in a current persistence, audit, projection, or workflow contract.

## Why it exists

Gives lesson delayed screen a stable database identity so maintenance and optional operational work remains inspectable without becoming learner-state authority. It preserves the decision trail and is never cleared by derived-state rebuilds. Rows bind `lesson_id`, `node_id`, `item_id`, making the operational relationship explicit. ^table-purpose

> [!quote] Migration design note
> lesson_delayed_screens (RECEIPT, append-only, new): each screen of a generated delayed check a partial receipt committed, made when the check is served (teacher.delayed_generated, followup_run.lesson_delayed): the lesson's latest journalled turn it read (turn_seq), its verdict ('passed' or the refusing gate) and its receipt. The serving build publishes such a check only while the lesson's latest turn is the turn of its latest passing screen, so a check screened again after the lesson went on keeps one row per screen (UNIQUE per check and turn). Nothing replays it and it has no replayer. Written only at the open-lessons tag, so its inserts join the writer fence.

It belongs to the **operations** navigation family. The family context lives in [[Database Catalog#Operations]]. Its persistence behavior follows [[Table Roles#Receipt]].

## Persistence and lifecycle contract

- **Role:** `receipt` — Historical audit/decision receipt. It is preserved and never rebuilt.
- **Functionality status:** `active`.
- **Introduced by:** `migrations/282_lesson_partial_receipts.sql`.
- **Schema touched by:** `282_lesson_partial_receipts.sql`.
- **Rebuild owner:** none; this table is preserved by the rebuild umbrella.

For the distinction between SQLite state and human-authored vault files, see [[State and Persistence]]. For whole-vault creation and opening behavior, see [[Vault Lifecycle]]. ^table-lifecycle

## Columns

| Column | SQLite type | Required | Default | Key | Operational reading |
|---|---|---:|---|---|---|
| `id` | `TEXT` | no | — | PRIMARY KEY | Stored value |
| `lesson_id` | `TEXT` | yes | — | FK → [[Reference/Database/Tables/lessons\|lessons.id]] | Stored value |
| `node_id` | `TEXT` | yes | — | — | Application-validated soft reference |
| `purpose` | `TEXT` | yes | — | — | Stored value |
| `item_id` | `TEXT` | yes | — | — | Application-validated soft reference |
| `turn_seq` | `INTEGER` | yes | — | — | Stored value |
| `verdict` | `TEXT` | yes | — | — | Stored value |
| `screen_json` | `TEXT` | yes | — | — | JSON-encoded structured payload |
| `algorithm_version` | `TEXT` | yes | — | — | Stored value |
| `created_at` | `TEXT` | yes | — | — | Timestamp (ISO-8601 UTC text) |

## Relationships and access paths

Declared SQLite foreign keys:

- `lesson_id` → [[Reference/Database/Tables/lessons|`lessons.id`]]; on delete `NO ACTION`, on update `NO ACTION`.

Indexes and uniqueness:

- `sqlite_autoindex_lesson_delayed_screens_2` on `lesson_id`, `node_id`, `purpose`, `turn_seq` (unique).
- `sqlite_autoindex_lesson_delayed_screens_1` on `id` (unique).

Database triggers:

- `lesson_delayed_screens_no_delete` — schema-enforced lifecycle or immutability constraint.
- `lesson_delayed_screens_no_update` — schema-enforced lifecycle or immutability constraint.
- `writer_fence_lesson_delayed_screens_insert` — schema-enforced lifecycle or immutability constraint.

## Who calls it

### Repository access surface

None found by exact static reference scan.

### Direct SQL readers

- `src/learnloop/db/stores/lessons.py`
- `src/learnloop/teacher/delayed_generated.py`

### Direct SQL writers

None found by exact static reference scan.

### Upstream callers of the repository access surface

None found by exact static reference scan.

> [!note] Static-reference boundary
> These lists are evidence from exact table-name SQL and repository-method calls. Dynamic dispatch and higher-level tests may exercise the table without spelling its name.

## Tests that define behavior

- `tests/lesson_partial_receipts_migration_helpers.py`
- `tests/test_check_end_screen_records.py`
- `tests/test_lesson_partial_receipts_migration.py`
- `tests/test_lesson_steps_ls6a_drain.py`
- `tests/test_teacher_te8a_serve_screen.py`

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
CREATE TABLE lesson_delayed_screens (
  id TEXT PRIMARY KEY,
  lesson_id TEXT NOT NULL REFERENCES lessons(id),
  node_id TEXT NOT NULL,
  purpose TEXT NOT NULL CHECK (purpose IN ('retention')),
  item_id TEXT NOT NULL,
  turn_seq INTEGER NOT NULL CHECK (turn_seq >= 0),
  verdict TEXT NOT NULL,
  screen_json TEXT NOT NULL,
  algorithm_version TEXT NOT NULL,
  created_at TEXT NOT NULL,
  UNIQUE (lesson_id, node_id, purpose, turn_seq)
);
```

## Related notes

- [[Database Catalog#Operations|Sibling tables in this family]]
- [[Table Roles#Receipt|receipt policy]]
- [[Rebuild Ownership]]
- [[State and Persistence]]
- [[Vault Lifecycle]]
