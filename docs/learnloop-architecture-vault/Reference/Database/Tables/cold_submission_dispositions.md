---
title: "cold_submission_dispositions"
status: "current"
doc_version: "1.0"
architecture_version: "post-refactor"
last_verified: "2026-09-23"
aliases:
  - "state.sqlite cold_submission_dispositions"
  - "table cold_submission_dispositions"
table_name: "cold_submission_dispositions"
table_role: "receipt"
functionality_status: "active"
domain_family: "operations"
introduced_in: "284_lesson_boundary_debts_and_cold_outcomes.sql"
generated: true
source_paths:
  - "src/learnloop/db/table_roles.py"
  - "migrations/284_lesson_boundary_debts_and_cold_outcomes.sql"
  - "src/learnloop/attempts/cold_outcomes.py"
  - "src/learnloop/db/stores/cold_submissions.py"
tags:
  - "learnloop/database/table"
  - "learnloop/database/role/receipt"
  - "learnloop/status/active"
  - "learnloop/domain/operations"
---

# `cold_submission_dispositions`

> [!info] Active
> The table participates in a current persistence, audit, projection, or workflow contract.

## Why it exists

Gives cold submission disposition a stable database identity so maintenance and optional operational work remains inspectable without becoming learner-state authority. It preserves the decision trail and is never cleared by derived-state rebuilds. Rows bind `admission_id`, `attempt_id`, `refusal_reason`, making the operational relationship explicit. ^table-purpose

It belongs to the **operations** navigation family. The family context lives in [[Database Catalog#Operations]]. Its persistence behavior follows [[Table Roles#Receipt]].

## Persistence and lifecycle contract

- **Role:** `receipt` — Historical audit/decision receipt. It is preserved and never rebuilt.
- **Functionality status:** `active`.
- **Introduced by:** `migrations/284_lesson_boundary_debts_and_cold_outcomes.sql`.
- **Schema touched by:** `284_lesson_boundary_debts_and_cold_outcomes.sql`.
- **Rebuild owner:** none; this table is preserved by the rebuild umbrella.

For the distinction between SQLite state and human-authored vault files, see [[State and Persistence]]. For whole-vault creation and opening behavior, see [[Vault Lifecycle]]. ^table-lifecycle

## Columns

| Column | SQLite type | Required | Default | Key | Operational reading |
|---|---|---:|---|---|---|
| `id` | `TEXT` | no | — | PRIMARY KEY | Stored value |
| `admission_id` | `TEXT` | yes | — | FK → [[Reference/Database/Tables/cold_submission_admissions\|cold_submission_admissions.id]] | Stored value |
| `disposition` | `TEXT` | yes | — | — | Stored value |
| `attempt_id` | `TEXT` | no | — | — | Application-validated soft reference |
| `refusal_reason` | `TEXT` | no | — | — | Stored value |
| `late_reveal_ids_json` | `TEXT` | yes | — | — | JSON-encoded structured payload |
| `late_check_ids_json` | `TEXT` | yes | — | — | JSON-encoded structured payload |
| `late_decisive` | `INTEGER` | yes | — | — | Stored value |
| `decided_at` | `TEXT` | yes | — | — | Timestamp (ISO-8601 UTC text) |

## Relationships and access paths

Declared SQLite foreign keys:

- `admission_id` → [[Reference/Database/Tables/cold_submission_admissions|`cold_submission_admissions.id`]]; on delete `NO ACTION`, on update `NO ACTION`.

Indexes and uniqueness:

- `cold_submission_dispositions_at` on `decided_at`.
- `sqlite_autoindex_cold_submission_dispositions_2` on `admission_id` (unique).
- `sqlite_autoindex_cold_submission_dispositions_1` on `id` (unique).

Database triggers:

- `cold_submission_dispositions_no_delete` — schema-enforced lifecycle or immutability constraint.
- `cold_submission_dispositions_no_update` — schema-enforced lifecycle or immutability constraint.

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

- `tests/boundary_debts_migration_helpers.py`
- `tests/lesson_steps_ls6a_helpers.py`
- `tests/test_lesson_steps_ls6a_census.py`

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
CREATE TABLE cold_submission_dispositions (
  id TEXT PRIMARY KEY,
  admission_id TEXT NOT NULL UNIQUE REFERENCES cold_submission_admissions(id),
  disposition TEXT NOT NULL CHECK (disposition IN ('attempt_recorded', 'refused_at_application', 'refused_on_resend')),
  attempt_id TEXT,
  refusal_reason TEXT,
  late_reveal_ids_json TEXT NOT NULL,
  late_check_ids_json TEXT NOT NULL,
  late_decisive INTEGER NOT NULL CHECK (late_decisive IN (0, 1)),
  decided_at TEXT NOT NULL,
  CHECK ((disposition = 'attempt_recorded') = (attempt_id IS NOT NULL)),
  CHECK ((disposition = 'attempt_recorded') = (refusal_reason IS NULL))
);
```

## Related notes

- [[Database Catalog#Operations|Sibling tables in this family]]
- [[Table Roles#Receipt|receipt policy]]
- [[Rebuild Ownership]]
- [[State and Persistence]]
- [[Vault Lifecycle]]
