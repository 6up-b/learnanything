---
title: "evidence_submission_help"
status: "current"
doc_version: "1.0"
architecture_version: "post-refactor"
last_verified: "2026-09-23"
aliases:
  - "state.sqlite evidence_submission_help"
  - "table evidence_submission_help"
table_name: "evidence_submission_help"
table_role: "raw_ledger"
functionality_status: "active"
domain_family: "operations"
introduced_in: "285_evidence_order_and_submissions.sql"
generated: true
source_paths:
  - "src/learnloop/db/table_roles.py"
  - "migrations/285_evidence_order_and_submissions.sql"
  - "src/learnloop/db/stores/evidence_submissions.py"
tags:
  - "learnloop/database/table"
  - "learnloop/database/role/raw-ledger"
  - "learnloop/status/active"
  - "learnloop/domain/operations"
---

# `evidence_submission_help`

> [!info] Active
> The table participates in a current persistence, audit, projection, or workflow contract.

## Why it exists

Gives evidence submission help a stable database identity so maintenance and optional operational work remains inspectable without becoming learner-state authority. It supplies replay-stable input rather than a disposable cache. Rows bind `submission_id`, `help_id`, `help_kind`, making the operational relationship explicit. ^table-purpose

> [!quote] Migration design note
> evidence_submission_help (RAW_LEDGER, append-only, new): the help a submission had taken when it became final, by row id, so an application can attach exactly these rows and a later answer can count what came after. Written with its record in one capture and never later: each row takes a distinct ordinal below its record's help_row_count, so once the declared rows exist no row can be added, and checking it costs one lookup of the record per row.

It belongs to the **operations** navigation family. The family context lives in [[Database Catalog#Operations]]. Its persistence behavior follows [[Table Roles#Raw Ledger]].

## Persistence and lifecycle contract

- **Role:** `raw_ledger` — Authoritative replay input or mixed authoritative state. The rebuild umbrella preserves it.
- **Functionality status:** `active`.
- **Introduced by:** `migrations/285_evidence_order_and_submissions.sql`.
- **Schema touched by:** `285_evidence_order_and_submissions.sql`.
- **Rebuild owner:** none; this table is preserved by the rebuild umbrella.

For the distinction between SQLite state and human-authored vault files, see [[State and Persistence]]. For whole-vault creation and opening behavior, see [[Vault Lifecycle]]. ^table-lifecycle

## Columns

| Column | SQLite type | Required | Default | Key | Operational reading |
|---|---|---:|---|---|---|
| `submission_id` | `TEXT` | yes | — | PRIMARY KEY; FK → [[Reference/Database/Tables/evidence_submissions\|evidence_submissions.id]] | Stored value |
| `ordinal` | `INTEGER` | yes | — | — | Stored value |
| `help_kind` | `TEXT` | yes | — | PRIMARY KEY | Stored value |
| `help_id` | `TEXT` | yes | — | PRIMARY KEY | Stored value |
| `counted_as` | `TEXT` | yes | — | — | Stored value |

## Relationships and access paths

Declared SQLite foreign keys:

- `submission_id` → [[Reference/Database/Tables/evidence_submissions|`evidence_submissions.id`]]; on delete `NO ACTION`, on update `NO ACTION`.

Indexes and uniqueness:

- `idx_evidence_submission_help_row` on `help_kind`, `help_id`.
- `sqlite_autoindex_evidence_submission_help_2` on `submission_id`, `ordinal` (unique).
- `sqlite_autoindex_evidence_submission_help_1` on `submission_id`, `help_kind`, `help_id` (unique).

Database triggers:

- `evidence_submission_help_closed` — schema-enforced lifecycle or immutability constraint.
- `evidence_submission_help_no_delete` — schema-enforced lifecycle or immutability constraint.
- `evidence_submission_help_no_replace` — schema-enforced lifecycle or immutability constraint.
- `evidence_submission_help_no_update` — schema-enforced lifecycle or immutability constraint.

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

- `tests/evidence_order_migration_helpers.py`
- `tests/lesson_steps_ls6b_census_helpers.py`
- `tests/lesson_steps_ls6b_helpers.py`
- `tests/test_lesson_steps_ls6b_order.py`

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
CREATE TABLE evidence_submission_help (
  submission_id TEXT NOT NULL REFERENCES evidence_submissions(id),
  ordinal INTEGER NOT NULL CHECK (ordinal >= 0),
  help_kind TEXT NOT NULL CHECK (help_kind IN ('help_assist', 'question_event')),
  help_id TEXT NOT NULL,
  counted_as TEXT NOT NULL CHECK (counted_as IN ('hint', 'worked', 'held', 'primed', 'none')),
  PRIMARY KEY (submission_id, help_kind, help_id),
  UNIQUE (submission_id, ordinal)
);
```

## Related notes

- [[Database Catalog#Operations|Sibling tables in this family]]
- [[Table Roles#Raw Ledger|raw_ledger policy]]
- [[Rebuild Ownership]]
- [[State and Persistence]]
- [[Vault Lifecycle]]
