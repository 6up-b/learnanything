---
title: "lesson_turns"
status: "current"
doc_version: "1.0"
architecture_version: "post-refactor"
last_verified: "2026-09-23"
aliases:
  - "state.sqlite lesson_turns"
  - "table lesson_turns"
table_name: "lesson_turns"
table_role: "raw_ledger"
functionality_status: "active"
domain_family: "operations"
introduced_in: "234_teacher_lessons.sql"
generated: true
source_paths:
  - "src/learnloop/db/table_roles.py"
  - "migrations/234_teacher_lessons.sql"
  - "src/learnloop/adaptive_difficulty/column_classes.py"
  - "src/learnloop/adaptive_difficulty/protected_tables.py"
  - "src/learnloop/db/lesson_replies.py"
  - "src/learnloop/db/stores/lessons.py"
  - "src/learnloop/diagnosis/text_gaps/jobs.py"
  - "src/learnloop/diagnosis/text_gaps/sources.py"
  - "src/learnloop/scheduling/lesson_delayed_serve.py"
tags:
  - "learnloop/database/table"
  - "learnloop/database/role/raw-ledger"
  - "learnloop/status/active"
  - "learnloop/domain/operations"
---

# `lesson_turns`

> [!info] Active
> The table participates in a current persistence, audit, projection, or workflow contract.

## Why it exists

Gives lesson turn a stable database identity so maintenance and optional operational work remains inspectable without becoming learner-state authority. It supplies replay-stable input rather than a disposable cache. Rows bind `lesson_id`, `payload_hash`, `seq`, making the operational relationship explicit. ^table-purpose

It belongs to the **operations** navigation family. The family context lives in [[Database Catalog#Operations]]. Its persistence behavior follows [[Table Roles#Raw Ledger]].

## Persistence and lifecycle contract

- **Role:** `raw_ledger` — Authoritative replay input or mixed authoritative state. The rebuild umbrella preserves it.
- **Functionality status:** `active`.
- **Introduced by:** `migrations/234_teacher_lessons.sql`.
- **Schema touched by:** `234_teacher_lessons.sql`, `247_lesson_episodes.sql`, `248_teacher_te2_sources.sql`, `266_reader_workbench_pads.sql`, `282_lesson_partial_receipts.sql`.
- **Rebuild owner:** none; this table is preserved by the rebuild umbrella.

For the distinction between SQLite state and human-authored vault files, see [[State and Persistence]]. For whole-vault creation and opening behavior, see [[Vault Lifecycle]]. ^table-lifecycle

## Columns

| Column | SQLite type | Required | Default | Key | Operational reading |
|---|---|---:|---|---|---|
| `id` | `TEXT` | no | — | PRIMARY KEY | Stored value |
| `lesson_id` | `TEXT` | yes | — | FK → [[Reference/Database/Tables/lessons\|lessons.id]] | Stored value |
| `seq` | `INTEGER` | yes | — | — | Stored value |
| `actor` | `TEXT` | yes | — | — | Stored value |
| `action` | `TEXT` | yes | — | — | Stored value |
| `validation` | `TEXT` | yes | — | — | Stored value |
| `refs_json` | `TEXT` | yes | `'{}'` | — | JSON-encoded structured payload |
| `payload_hash` | `TEXT` | no | — | — | Stored value |
| `created_at` | `TEXT` | yes | — | — | Timestamp (ISO-8601 UTC text) |

## Relationships and access paths

Declared SQLite foreign keys:

- `lesson_id` → [[Reference/Database/Tables/lessons|`lessons.id`]]; on delete `NO ACTION`, on update `NO ACTION`.

Indexes and uniqueness:

- `sqlite_autoindex_lesson_turns_2` on `lesson_id`, `seq` (unique).
- `sqlite_autoindex_lesson_turns_1` on `id` (unique).

Database triggers:

- `lesson_turns_no_delete` — schema-enforced lifecycle or immutability constraint.
- `lesson_turns_no_update` — schema-enforced lifecycle or immutability constraint.

## Who calls it

### Repository access surface

None found by exact static reference scan.

### Direct SQL readers

- `src/learnloop/db/lesson_replies.py`
- `src/learnloop/db/stores/lessons.py`
- `src/learnloop/diagnosis/text_gaps/sources.py`
- `src/learnloop/scheduling/lesson_delayed_serve.py`
- `src/learnloop/teacher/delayed_drain.py`
- `src/learnloop/teacher/delayed_generated.py`
- `src/learnloop/teacher/diagnosed_sources.py`
- `src/learnloop/teacher/lesson_reply_report.py`
- `src/learnloop/teacher/open_lessons.py`
- `src/learnloop/teacher/summaries.py`

### Direct SQL writers

- `src/learnloop/db/stores/lessons.py`

### Upstream callers of the repository access surface

None found by exact static reference scan.

> [!note] Static-reference boundary
> These lists are evidence from exact table-name SQL and repository-method calls. Dynamic dispatch and higher-level tests may exercise the table without spelling its name.

## Tests that define behavior

- `tests/lesson_steps_ls5_helpers.py`
- `tests/teacher_te1_migration_helpers.py`
- `tests/teacher_te1_review_fixes_helpers.py`
- `tests/teacher_te2_probes_helpers.py`
- `tests/test_check_end_screen_records.py`
- `tests/test_followups_batch5_lesson.py`
- `tests/test_followups_batch5_recap_dependencies.py`
- `tests/test_followups_batch5_recap_protection.py`
- `tests/test_ih7_lesson_sources_follow_diagnosis.py`
- `tests/test_lesson_answer_turns.py`
- `tests/test_lesson_close_keeps_saved_answer.py`
- `tests/test_lesson_list_positions.py`
- `tests/test_lesson_steps_ls2.py`
- `tests/test_lesson_steps_ls3.py`
- `tests/test_lesson_steps_ls5.py`
- `tests/test_lesson_steps_ls6a_drain.py`
- `tests/test_live_dialogue_contract_baseline.py`
- `tests/test_reader_rd9a_fix.py`
- `tests/test_reader_rw5d_p4b_teacher_visuals.py`
- `tests/test_reveal_adjudication_stored_script.py`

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
CREATE TABLE lesson_turns (
  id TEXT PRIMARY KEY,
  lesson_id TEXT NOT NULL REFERENCES lessons(id),
  seq INTEGER NOT NULL CHECK (seq >= 1),
  actor TEXT NOT NULL CHECK (actor IN ('teacher', 'learner', 'code')),
  action TEXT NOT NULL,
  validation TEXT NOT NULL CHECK (validation IN ('ok', 'invalid', 'refused', 'withheld')),
  refs_json TEXT NOT NULL DEFAULT '{}',
  payload_hash TEXT,
  created_at TEXT NOT NULL,
  UNIQUE (lesson_id, seq)
);
```

## Related notes

- [[Database Catalog#Operations|Sibling tables in this family]]
- [[Table Roles#Raw Ledger|raw_ledger policy]]
- [[Rebuild Ownership]]
- [[State and Persistence]]
- [[Vault Lifecycle]]
