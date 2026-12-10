---
title: "cold_submission_admissions"
status: "current"
doc_version: "1.0"
architecture_version: "post-refactor"
last_verified: "2026-09-23"
aliases:
  - "state.sqlite cold_submission_admissions"
  - "table cold_submission_admissions"
table_name: "cold_submission_admissions"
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

# `cold_submission_admissions`

> [!info] Active
> The table participates in a current persistence, audit, projection, or workflow contract.

## Why it exists

Gives cold submission admission a stable database identity so maintenance and optional operational work remains inspectable without becoming learner-state authority. It preserves the decision trail and is never cleared by derived-state rebuilds. Rows bind `submission_id`, `practice_item_id`, `evidence_submission_id`, making the operational relationship explicit. ^table-purpose

It belongs to the **operations** navigation family. The family context lives in [[Database Catalog#Operations]]. Its persistence behavior follows [[Table Roles#Receipt]].

## Persistence and lifecycle contract

- **Role:** `receipt` — Historical audit/decision receipt. It is preserved and never rebuilt.
- **Functionality status:** `active`.
- **Introduced by:** `migrations/284_lesson_boundary_debts_and_cold_outcomes.sql`.
- **Schema touched by:** `284_lesson_boundary_debts_and_cold_outcomes.sql`, `285_evidence_order_and_submissions.sql`.
- **Rebuild owner:** none; this table is preserved by the rebuild umbrella.

For the distinction between SQLite state and human-authored vault files, see [[State and Persistence]]. For whole-vault creation and opening behavior, see [[Vault Lifecycle]]. ^table-lifecycle

## Columns

| Column | SQLite type | Required | Default | Key | Operational reading |
|---|---|---:|---|---|---|
| `id` | `TEXT` | no | — | PRIMARY KEY | Stored value |
| `submission_id` | `TEXT` | yes | — | — | Application-validated soft reference |
| `payload_hash` | `TEXT` | yes | — | — | Stored value |
| `practice_item_id` | `TEXT` | yes | — | — | Application-validated soft reference |
| `measurement_key` | `TEXT` | yes | — | — | Stored value |
| `door` | `TEXT` | yes | — | — | Stored value |
| `decision` | `TEXT` | yes | — | — | Stored value |
| `refusal_reason` | `TEXT` | no | — | — | Stored value |
| `refusal_reveal_ids_json` | `TEXT` | yes | — | — | JSON-encoded structured payload |
| `seen_reveal_ids_json` | `TEXT` | yes | — | — | JSON-encoded structured payload |
| `seen_check_ids_json` | `TEXT` | yes | — | — | JSON-encoded structured payload |
| `door_primed` | `INTEGER` | yes | — | — | Stored value |
| `door_auto_primed` | `INTEGER` | yes | — | — | Stored value |
| `door_exposed` | `INTEGER` | yes | — | — | Stored value |
| `reveal_watermark` | `INTEGER` | no | — | — | Stored value |
| `admitted_at` | `TEXT` | yes | — | — | Timestamp (ISO-8601 UTC text) |
| `evidence_submission_id` | `TEXT` | no | — | FK → [[Reference/Database/Tables/evidence_submissions\|evidence_submissions.id]] | Stored value |

## Relationships and access paths

Declared SQLite foreign keys:

- `evidence_submission_id` → [[Reference/Database/Tables/evidence_submissions|`evidence_submissions.id`]]; on delete `NO ACTION`, on update `NO ACTION`.

Indexes and uniqueness:

- `cold_submission_admissions_at` on `admitted_at`.
- `sqlite_autoindex_cold_submission_admissions_2` on `submission_id`, `payload_hash`, `measurement_key` (unique).
- `sqlite_autoindex_cold_submission_admissions_1` on `id` (unique).

Database triggers:

- `cold_submission_admissions_no_delete` — schema-enforced lifecycle or immutability constraint.
- `cold_submission_admissions_no_update` — schema-enforced lifecycle or immutability constraint.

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
- `tests/evidence_order_migration_helpers.py`
- `tests/evidence_shadow_helpers.py`
- `tests/lesson_steps_ls6a_helpers.py`
- `tests/lesson_steps_ls6b_census_helpers.py`
- `tests/test_evidence_order_migration.py`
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
CREATE TABLE cold_submission_admissions (
  id TEXT PRIMARY KEY,
  submission_id TEXT NOT NULL,
  payload_hash TEXT NOT NULL,
  practice_item_id TEXT NOT NULL,
  measurement_key TEXT NOT NULL,
  door TEXT NOT NULL,
  decision TEXT NOT NULL CHECK (decision IN ('admitted', 'refused_before_grading')),
  refusal_reason TEXT,
  refusal_reveal_ids_json TEXT NOT NULL,
  seen_reveal_ids_json TEXT NOT NULL,
  seen_check_ids_json TEXT NOT NULL,
  door_primed INTEGER NOT NULL CHECK (door_primed IN (0, 1)),
  door_auto_primed INTEGER NOT NULL CHECK (door_auto_primed IN (0, 1)),
  door_exposed INTEGER NOT NULL CHECK (door_exposed IN (0, 1)),
  reveal_watermark INTEGER,
  admitted_at TEXT NOT NULL, evidence_submission_id TEXT REFERENCES evidence_submissions(id),
  UNIQUE (submission_id, payload_hash, measurement_key),
  CHECK ((decision = 'refused_before_grading') = (refusal_reason IS NOT NULL))
);
```

## Related notes

- [[Database Catalog#Operations|Sibling tables in this family]]
- [[Table Roles#Receipt|receipt policy]]
- [[Rebuild Ownership]]
- [[State and Persistence]]
- [[Vault Lifecycle]]
