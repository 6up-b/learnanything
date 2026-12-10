---
title: "reveal_judgment_inputs"
status: "current"
doc_version: "1.0"
architecture_version: "post-refactor"
last_verified: "2026-09-23"
aliases:
  - "state.sqlite reveal_judgment_inputs"
  - "table reveal_judgment_inputs"
table_name: "reveal_judgment_inputs"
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
  - "src/learnloop/db/evidence_order.py"
  - "src/learnloop/db/stores/reveal_verdicts.py"
  - "src/learnloop/db/writer_fence.py"
  - "src/learnloop/tutor/reveal_inputs.py"
tags:
  - "learnloop/database/table"
  - "learnloop/database/role/raw-ledger"
  - "learnloop/status/active"
  - "learnloop/domain/operations"
---

# `reveal_judgment_inputs`

> [!info] Active
> The table participates in a current persistence, audit, projection, or workflow contract.

## Why it exists

Gives reveal judgment input a stable database identity so maintenance and optional operational work remains inspectable without becoming learner-state authority. It supplies replay-stable input rather than a disposable cache. Rows bind `display_id`, `practice_item_id`, `contract_version_id`, making the operational relationship explicit. ^table-purpose

> [!quote] Migration design note
> The judgment's input, recorded when the help is shown (what was shown, the question as presented, the learner's own work before it), so the job that judges at once and the start-up sweep after a restart judge the same content. One row per display and item; a display without one is never judged (its verdict is no_input and the count decides).

It belongs to the **operations** navigation family. The family context lives in [[Database Catalog#Operations]]. Its persistence behavior follows [[Table Roles#Raw Ledger]].

## Persistence and lifecycle contract

- **Role:** `raw_ledger` — Authoritative replay input or mixed authoritative state. The rebuild umbrella preserves it.
- **Functionality status:** `active`.
- **Introduced by:** `migrations/281_reveal_verdicts.sql`.
- **Schema touched by:** `281_reveal_verdicts.sql`, `285_evidence_order_and_submissions.sql`.
- **Rebuild owner:** none; this table is preserved by the rebuild umbrella.

For the distinction between SQLite state and human-authored vault files, see [[State and Persistence]]. For whole-vault creation and opening behavior, see [[Vault Lifecycle]]. ^table-lifecycle

## Columns

| Column | SQLite type | Required | Default | Key | Operational reading |
|---|---|---:|---|---|---|
| `id` | `TEXT` | yes | — | PRIMARY KEY | Stored value |
| `display_kind` | `TEXT` | yes | — | — | Stored value |
| `display_id` | `TEXT` | yes | — | — | Application-validated soft reference |
| `practice_item_id` | `TEXT` | yes | — | — | Application-validated soft reference |
| `contract_version_id` | `TEXT` | no | — | — | Application-validated soft reference |
| `input_json` | `TEXT` | yes | — | — | JSON-encoded structured payload |
| `input_hash` | `TEXT` | yes | — | — | Stored value |
| `recorded_at` | `TEXT` | yes | — | — | Timestamp (ISO-8601 UTC text) |
| `evidence_seq` | `INTEGER` | no | — | — | Stored value |

## Relationships and access paths

No SQLite foreign key is declared. Identifier-looking columns are application-validated soft references where applicable; this is common for YAML-owned entities and cross-generation compatibility seams.

Indexes and uniqueness:

- `idx_reveal_judgment_inputs_evidence_seq` on `evidence_seq` (unique).
- `sqlite_autoindex_reveal_judgment_inputs_2` on `display_kind`, `display_id`, `practice_item_id` (unique).
- `sqlite_autoindex_reveal_judgment_inputs_1` on `id` (unique).

Database triggers:

- `reveal_judgment_inputs_no_delete` — schema-enforced lifecycle or immutability constraint.
- `reveal_judgment_inputs_no_replace` — schema-enforced lifecycle or immutability constraint.
- `reveal_judgment_inputs_no_update` — schema-enforced lifecycle or immutability constraint.
- `reveal_judgment_inputs_place_given_once` — schema-enforced lifecycle or immutability constraint.
- `writer_fence_reveal_judgment_inputs_insert` — schema-enforced lifecycle or immutability constraint.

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
- `tests/reveal_verdicts_migration_helpers.py`
- `tests/test_evidence_order_migration.py`
- `tests/test_lesson_steps_ls6b_census.py`
- `tests/test_lesson_steps_ls6b_order.py`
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
CREATE TABLE reveal_judgment_inputs (
  id TEXT PRIMARY KEY NOT NULL,
  display_kind TEXT NOT NULL CHECK (display_kind IN ('tutor_answer')),
  display_id TEXT NOT NULL,
  practice_item_id TEXT NOT NULL,
  contract_version_id TEXT,
  input_json TEXT NOT NULL CHECK (json_valid(input_json) AND json_type(input_json) = 'object'),
  input_hash TEXT NOT NULL,
  recorded_at TEXT NOT NULL, evidence_seq INTEGER,
  UNIQUE (display_kind, display_id, practice_item_id)
);
```

## Related notes

- [[Database Catalog#Operations|Sibling tables in this family]]
- [[Table Roles#Raw Ledger|raw_ledger policy]]
- [[Rebuild Ownership]]
- [[State and Persistence]]
- [[Vault Lifecycle]]
