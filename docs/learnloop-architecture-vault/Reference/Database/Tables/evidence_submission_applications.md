---
title: "evidence_submission_applications"
status: "current"
doc_version: "1.0"
architecture_version: "post-refactor"
last_verified: "2026-09-23"
aliases:
  - "state.sqlite evidence_submission_applications"
  - "table evidence_submission_applications"
table_name: "evidence_submission_applications"
table_role: "raw_ledger"
functionality_status: "active"
domain_family: "operations"
introduced_in: "285_evidence_order_and_submissions.sql"
generated: true
source_paths:
  - "src/learnloop/db/table_roles.py"
  - "migrations/285_evidence_order_and_submissions.sql"
  - "src/learnloop/db/evidence_order.py"
  - "src/learnloop/db/stores/evidence_submissions.py"
  - "src/learnloop/db/writer_fence.py"
tags:
  - "learnloop/database/table"
  - "learnloop/database/role/raw-ledger"
  - "learnloop/status/active"
  - "learnloop/domain/operations"
---

# `evidence_submission_applications`

> [!info] Active
> The table participates in a current persistence, audit, projection, or workflow contract.

## Why it exists

Gives evidence submission application a stable database identity so maintenance and optional operational work remains inspectable without becoming learner-state authority. It supplies replay-stable input rather than a disposable cache. Rows bind `owner_id`, `submission_id`, `practice_item_id`, making the operational relationship explicit. ^table-purpose

> [!quote] Migration design note
> evidence_submission_applications (RAW_LEDGER, append-only, new): which record an attempt or a causal report was applied from, written in the application's own transaction; applied_position is the evidence order's maximum then. A later reader finds an attempt's record here, and a future capture reads the item's frontier and anchors from here. An application must agree with its record (owner kind, item and interpretation), so no application can carry another record's anchors. owner_id names no foreign key: a regrade or a replay re-applies attempts in place, and the link must outlive any such rewrite.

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
| `owner_kind` | `TEXT` | yes | — | PRIMARY KEY | Stored value |
| `owner_id` | `TEXT` | yes | — | PRIMARY KEY | Stored value |
| `submission_id` | `TEXT` | yes | — | FK → [[Reference/Database/Tables/evidence_submissions\|evidence_submissions.id]] | Stored value |
| `practice_item_id` | `TEXT` | no | — | — | Application-validated soft reference |
| `interpretation` | `TEXT` | yes | — | — | Stored value |
| `applied_position` | `INTEGER` | yes | — | — | Stored value |
| `applied_at` | `TEXT` | yes | — | — | Timestamp (ISO-8601 UTC text) |

## Relationships and access paths

Declared SQLite foreign keys:

- `submission_id` → [[Reference/Database/Tables/evidence_submissions|`evidence_submissions.id`]]; on delete `NO ACTION`, on update `NO ACTION`.

Indexes and uniqueness:

- `idx_evidence_submission_applications_record` on `submission_id`.
- `idx_evidence_submission_applications_item` on `practice_item_id`, `interpretation`, `applied_position`.
- `idx_evidence_submission_applications_position` on `applied_position`.
- `sqlite_autoindex_evidence_submission_applications_1` on `owner_kind`, `owner_id` (unique).

Database triggers:

- `evidence_submission_applications_no_delete` — schema-enforced lifecycle or immutability constraint.
- `evidence_submission_applications_no_replace` — schema-enforced lifecycle or immutability constraint.
- `evidence_submission_applications_no_update` — schema-enforced lifecycle or immutability constraint.
- `evidence_submission_applications_own_record` — schema-enforced lifecycle or immutability constraint.
- `writer_fence_evidence_submission_applications_insert` — schema-enforced lifecycle or immutability constraint.

## Who calls it

### Repository access surface

None found by exact static reference scan.

### Direct SQL readers

- `src/learnloop/db/evidence_order.py`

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
- `tests/test_lesson_steps_ls6b_census.py`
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
CREATE TABLE evidence_submission_applications (
  owner_kind TEXT NOT NULL CHECK (owner_kind IN ('attempt', 'causal_report')),
  owner_id TEXT NOT NULL,
  submission_id TEXT NOT NULL REFERENCES evidence_submissions(id),
  practice_item_id TEXT,
  interpretation TEXT NOT NULL CHECK (interpretation IN ('legacy', 'submit_order', 'historical')),
  applied_position INTEGER NOT NULL CHECK (applied_position >= 0),
  applied_at TEXT NOT NULL,
  PRIMARY KEY (owner_kind, owner_id)
);
```

## Related notes

- [[Database Catalog#Operations|Sibling tables in this family]]
- [[Table Roles#Raw Ledger|raw_ledger policy]]
- [[Rebuild Ownership]]
- [[State and Persistence]]
- [[Vault Lifecycle]]
