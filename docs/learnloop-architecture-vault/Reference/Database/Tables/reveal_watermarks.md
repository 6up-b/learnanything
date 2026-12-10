---
title: "reveal_watermarks"
status: "current"
doc_version: "1.0"
architecture_version: "post-refactor"
last_verified: "2026-09-23"
aliases:
  - "state.sqlite reveal_watermarks"
  - "table reveal_watermarks"
table_name: "reveal_watermarks"
table_role: "raw_ledger"
functionality_status: "active"
domain_family: "operations"
introduced_in: "281_reveal_verdicts.sql"
generated: true
source_paths:
  - "src/learnloop/db/table_roles.py"
  - "migrations/281_reveal_verdicts.sql"
  - "src/learnloop/adaptive_difficulty/column_classes.py"
  - "src/learnloop/adaptive_difficulty/protected_tables.py"
  - "src/learnloop/attempts/reveal_decisions.py"
  - "src/learnloop/db/stores/reveal_verdicts.py"
  - "src/learnloop/db/writer_fence.py"
  - "src/learnloop/serve_eligibility.py"
tags:
  - "learnloop/database/table"
  - "learnloop/database/role/raw-ledger"
  - "learnloop/status/active"
  - "learnloop/domain/operations"
---

# `reveal_watermarks`

> [!info] Active
> The table participates in a current persistence, audit, projection, or workflow contract.

## Why it exists

Gives reveal watermark a stable database identity so maintenance and optional operational work remains inspectable without becoming learner-state authority. It supplies replay-stable input rather than a disposable cache. Rows bind `owner_id`, `owner_kind`, `watermark`, making the operational relationship explicit. ^table-purpose

> [!quote] Migration design note
> What a decision knew of the verdicts: the largest verdict seq when it was taken (its watermark) and the verdicts that decided it, written in the decision's own transaction. A later read of that decision (a replay, a check as of the attempt) applies only verdicts at or below the watermark; an owner without a row applies none.

It belongs to the **operations** navigation family. The family context lives in [[Database Catalog#Operations]]. Its persistence behavior follows [[Table Roles#Raw Ledger]].

## Persistence and lifecycle contract

- **Role:** `raw_ledger` — Authoritative replay input or mixed authoritative state. The rebuild umbrella preserves it.
- **Functionality status:** `active`.
- **Introduced by:** `migrations/281_reveal_verdicts.sql`.
- **Schema touched by:** `281_reveal_verdicts.sql`.
- **Rebuild owner:** none; this table is preserved by the rebuild umbrella.

For the distinction between SQLite state and human-authored vault files, see [[State and Persistence]]. For whole-vault creation and opening behavior, see [[Vault Lifecycle]]. ^table-lifecycle

## Columns

| Column | SQLite type | Required | Default | Key | Operational reading |
|---|---|---:|---|---|---|
| `owner_kind` | `TEXT` | yes | — | PRIMARY KEY | Stored value |
| `owner_id` | `TEXT` | yes | — | PRIMARY KEY | Stored value |
| `watermark` | `INTEGER` | yes | — | — | Stored value |
| `verdict_ids_json` | `TEXT` | yes | — | — | JSON-encoded structured payload |
| `primed_by` | `TEXT` | no | — | — | Stored value |
| `recorded_at` | `TEXT` | yes | — | — | Timestamp (ISO-8601 UTC text) |

## Relationships and access paths

No SQLite foreign key is declared. Identifier-looking columns are application-validated soft references where applicable; this is common for YAML-owned entities and cross-generation compatibility seams.

Indexes and uniqueness:

- `sqlite_autoindex_reveal_watermarks_1` on `owner_kind`, `owner_id` (unique).

Database triggers:

- `reveal_watermarks_no_delete` — schema-enforced lifecycle or immutability constraint.
- `reveal_watermarks_no_replace` — schema-enforced lifecycle or immutability constraint.
- `reveal_watermarks_no_update` — schema-enforced lifecycle or immutability constraint.
- `writer_fence_reveal_watermarks_insert` — schema-enforced lifecycle or immutability constraint.

## Who calls it

### Repository access surface

None found by exact static reference scan.

### Direct SQL readers

- `src/learnloop/serve_eligibility.py`

### Direct SQL writers

None found by exact static reference scan.

### Upstream callers of the repository access surface

None found by exact static reference scan.

> [!note] Static-reference boundary
> These lists are evidence from exact table-name SQL and repository-method calls. Dynamic dispatch and higher-level tests may exercise the table without spelling its name.

## Tests that define behavior

- `tests/lesson_steps_ls6b_census_helpers.py`
- `tests/reveal_verdicts_migration_helpers.py`
- `tests/test_reveal_verdict_knowledge.py`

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
CREATE TABLE reveal_watermarks (
  owner_kind TEXT NOT NULL CHECK (owner_kind IN ('attempt')),
  owner_id TEXT NOT NULL,
  watermark INTEGER NOT NULL CHECK (watermark >= 0),
  verdict_ids_json TEXT NOT NULL CHECK (json_valid(verdict_ids_json) AND json_type(verdict_ids_json) = 'array'),
  primed_by TEXT CHECK (primed_by IS NULL OR primed_by IN ('verdict', 'count')),
  recorded_at TEXT NOT NULL,
  PRIMARY KEY (owner_kind, owner_id)
);
```

## Related notes

- [[Database Catalog#Operations|Sibling tables in this family]]
- [[Table Roles#Raw Ledger|raw_ledger policy]]
- [[Rebuild Ownership]]
- [[State and Persistence]]
- [[Vault Lifecycle]]
