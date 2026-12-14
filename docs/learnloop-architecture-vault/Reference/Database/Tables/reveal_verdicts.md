---
title: "reveal_verdicts"
status: "current"
doc_version: "1.0"
architecture_version: "post-refactor"
last_verified: "2026-09-23"
aliases:
  - "state.sqlite reveal_verdicts"
  - "table reveal_verdicts"
table_name: "reveal_verdicts"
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
  - "src/learnloop/adaptive_difficulty/serve_inputs.py"
  - "src/learnloop/algorithm_versions.py"
  - "src/learnloop/attempts/check_end_records.py"
  - "src/learnloop/attempts/coldness_receipt.py"
  - "src/learnloop/attempts/reveal_decisions.py"
  - "src/learnloop/attempts/reveal_verdict_job.py"
tags:
  - "learnloop/database/table"
  - "learnloop/database/role/raw-ledger"
  - "learnloop/status/active"
  - "learnloop/domain/operations"
---

# `reveal_verdicts`

> [!info] Active
> The table participates in a current persistence, audit, projection, or workflow contract.

## Why it exists

Gives reveal verdict a stable database identity so maintenance and optional operational work remains inspectable without becoming learner-state authority. It supplies replay-stable input rather than a disposable cache. Rows bind `display_id`, `practice_item_id`, `learning_object_id`, making the operational relationship explicit. ^table-purpose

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
| `id` | `TEXT` | yes | — | PRIMARY KEY | Stored value |
| `seq` | `INTEGER` | yes | — | — | Stored value |
| `display_kind` | `TEXT` | yes | — | — | Stored value |
| `display_id` | `TEXT` | yes | — | — | Application-validated soft reference |
| `practice_item_id` | `TEXT` | yes | — | — | Application-validated soft reference |
| `learning_object_id` | `TEXT` | no | — | — | Application-validated soft reference |
| `contract_version_id` | `TEXT` | no | — | — | Application-validated soft reference |
| `attempt_id` | `TEXT` | no | — | — | Application-validated soft reference |
| `basis` | `TEXT` | no | — | — | Stored value |
| `shown_hash` | `TEXT` | yes | — | — | Stored value |
| `input_hash` | `TEXT` | yes | — | — | Stored value |
| `displayed_at` | `TEXT` | yes | — | — | Timestamp (ISO-8601 UTC text) |
| `status` | `TEXT` | yes | — | — | Stored value |
| `gave_away_answer` | `INTEGER` | no | — | — | Stored value |
| `shows_any` | `INTEGER` | yes | `0` | — | Stored value |
| `key_stated` | `INTEGER` | yes | `0` | — | Stored value |
| `criteria_json` | `TEXT` | yes | — | — | JSON-encoded structured payload |
| `judgment_ids_json` | `TEXT` | yes | — | — | JSON-encoded structured payload |
| `model` | `TEXT` | no | — | — | Stored value |
| `question_set_version` | `TEXT` | yes | — | — | Stored value |
| `latency_ms` | `INTEGER` | no | — | — | Stored value |
| `known_at` | `TEXT` | yes | — | — | Timestamp (ISO-8601 UTC text) |

## Relationships and access paths

No SQLite foreign key is declared. Identifier-looking columns are application-validated soft references where applicable; this is common for YAML-owned entities and cross-generation compatibility seams.

Indexes and uniqueness:

- `idx_reveal_verdicts_learning_object` on `learning_object_id`, `displayed_at`.
- `idx_reveal_verdicts_item` on `practice_item_id`, `displayed_at`.
- `sqlite_autoindex_reveal_verdicts_3` on `display_kind`, `display_id`, `practice_item_id` (unique).
- `sqlite_autoindex_reveal_verdicts_2` on `seq` (unique).
- `sqlite_autoindex_reveal_verdicts_1` on `id` (unique).

Database triggers:

- `reveal_verdicts_no_delete` — schema-enforced lifecycle or immutability constraint.
- `reveal_verdicts_no_replace` — schema-enforced lifecycle or immutability constraint.
- `reveal_verdicts_no_update` — schema-enforced lifecycle or immutability constraint.
- `writer_fence_reveal_verdicts_insert` — schema-enforced lifecycle or immutability constraint.

## Who calls it

### Repository access surface

- `Repository.reveal_knowledge()`
- `Repository.reveal_verdict_rows_for_target()`

### Direct SQL readers

- `src/learnloop/attempts/reveal_verdict_job.py`
- `src/learnloop/db/stores/evidence_submissions.py`
- `src/learnloop/field/signals.py`
- `src/learnloop/serve_eligibility.py`
- `src/learnloop/substrate/intervention_outcomes.py`
- `src/learnloop/teacher/lesson_reply_report.py`

### Direct SQL writers

None found by exact static reference scan.

### Upstream callers of the repository access surface

None found by exact static reference scan.

> [!note] Static-reference boundary
> These lists are evidence from exact table-name SQL and repository-method calls. Dynamic dispatch and higher-level tests may exercise the table without spelling its name.

## Tests that define behavior

- `tests/identity_pins_helpers.py`
- `tests/lesson_steps_ls6b_census_helpers.py`
- `tests/reveal_feedback_helpers.py`
- `tests/reveal_verdicts_migration_helpers.py`
- `tests/test_architecture.py`
- `tests/test_lesson_reply_report.py`
- `tests/test_lesson_steps_ls6b_census.py`
- `tests/test_lesson_steps_ls6b_order.py`
- `tests/test_reveal_feedback.py`
- `tests/test_reveal_feedback_review.py`
- `tests/test_reveal_verdict_knowledge.py`
- `tests/test_reveal_verdicts.py`
- `tests/test_reveal_verdicts_migration.py`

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
CREATE TABLE reveal_verdicts (
  id TEXT PRIMARY KEY NOT NULL,
  seq INTEGER NOT NULL UNIQUE CHECK (seq > 0),
  display_kind TEXT NOT NULL CHECK (display_kind IN ('tutor_answer')),
  display_id TEXT NOT NULL,
  practice_item_id TEXT NOT NULL,
  learning_object_id TEXT,
  contract_version_id TEXT,
  attempt_id TEXT,
  basis TEXT,
  shown_hash TEXT NOT NULL,
  input_hash TEXT NOT NULL,
  displayed_at TEXT NOT NULL,
  status TEXT NOT NULL CHECK (status IN (
    'ok', 'unavailable', 'refused', 'failed', 'invalid', 'no_rubric', 'too_many_criteria', 'no_input',
    'budget_spent')),
  gave_away_answer INTEGER CHECK (gave_away_answer IS NULL OR gave_away_answer IN (0, 1)),
  shows_any INTEGER NOT NULL DEFAULT 0 CHECK (shows_any IN (0, 1)),
  key_stated INTEGER NOT NULL DEFAULT 0 CHECK (key_stated IN (0, 1)),
  criteria_json TEXT NOT NULL CHECK (json_valid(criteria_json) AND json_type(criteria_json) = 'array'),
  judgment_ids_json TEXT NOT NULL CHECK (json_valid(judgment_ids_json) AND json_type(judgment_ids_json) = 'array'),
  model TEXT,
  question_set_version TEXT NOT NULL,
  latency_ms INTEGER,
  known_at TEXT NOT NULL,
  CHECK (status = 'ok' OR (gave_away_answer IS NULL AND shows_any = 0)),
  CHECK (status != 'ok' OR gave_away_answer IS NOT NULL),
  UNIQUE (display_kind, display_id, practice_item_id)
);
```

## Related notes

- [[Database Catalog#Operations|Sibling tables in this family]]
- [[Table Roles#Raw Ledger|raw_ledger policy]]
- [[Rebuild Ownership]]
- [[State and Persistence]]
- [[Vault Lifecycle]]
