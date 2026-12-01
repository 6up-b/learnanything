---
title: "reader_section_progress"
status: "current"
doc_version: "1.0"
architecture_version: "post-refactor"
last_verified: "2026-09-23"
aliases:
  - "state.sqlite reader_section_progress"
  - "table reader_section_progress"
table_name: "reader_section_progress"
table_role: "workflow"
functionality_status: "active"
domain_family: "reader"
introduced_in: "106_reader_section_progress.sql"
generated: true
source_paths:
  - "src/learnloop/db/table_roles.py"
  - "migrations/106_reader_section_progress.sql"
  - "src/learnloop/adaptive_difficulty/column_classes.py"
  - "src/learnloop/adaptive_difficulty/material_view.py"
  - "src/learnloop/adaptive_difficulty/protected_tables.py"
  - "src/learnloop/adaptive_difficulty/reading.py"
  - "src/learnloop/attempts/salience_firewall.py"
  - "src/learnloop/curriculum/path_v3.py"
  - "src/learnloop/daily_plan/engine.py"
  - "src/learnloop/daily_plan/next_practice.py"
  - "src/learnloop/content/pipeline/add_source.py"
  - "src/learnloop/content/pipeline/reread.py"
  - "src/learnloop/content/sources/source_deletion.py"
  - "src/learnloop/daily_plan/reading.py"
  - "src/learnloop/reader/part_read.py"
tags:
  - "learnloop/database/table"
  - "learnloop/database/role/workflow"
  - "learnloop/status/active"
  - "learnloop/domain/reader"
---

# `reader_section_progress`

> [!info] Active
> The table participates in a current persistence, audit, projection, or workflow contract.

## Why it exists

Gives reader section progress a stable database identity so reader interactions remain anchored to durable source content as extraction and rendering evolve. It lets interrupted or asynchronous work resume without pretending in-flight state is historical evidence. Rows bind `extraction_id`, `section_id`, `generation_batch_id`, making the operational relationship explicit. ^table-purpose

> [!quote] Migration design note
> Durable per-section reading progress (reader-first seeding). Previously section reveal/completion lived only in React state and reset per source. generation_batch_id is the idempotence stamp for the section-completion practice-expansion trigger: NULL = not yet triggered; 'none_needed' = mapped to zero targets; else the enqueued batch id.

It belongs to the **reader** navigation family. The family context lives in [[Database Catalog#Reader]]. Its persistence behavior follows [[Table Roles#Workflow]].

## Persistence and lifecycle contract

- **Role:** `workflow` — Mutable queue, session, lease, or other in-flight workflow state. It is preserved across rebuilds.
- **Functionality status:** `active`.
- **Introduced by:** `migrations/106_reader_section_progress.sql`.
- **Schema touched by:** `106_reader_section_progress.sql`, `256_reader_seen_spans.sql`, `257_reader_topic_question_work.sql`, `259_reader_section_completion_cause.sql`, `276_writer_fence_more_writes.sql`.
- **Rebuild owner:** none; this table is preserved by the rebuild umbrella.

For the distinction between SQLite state and human-authored vault files, see [[State and Persistence]]. For whole-vault creation and opening behavior, see [[Vault Lifecycle]]. ^table-lifecycle

## Columns

| Column | SQLite type | Required | Default | Key | Operational reading |
|---|---|---:|---|---|---|
| `extraction_id` | `TEXT` | yes | — | PRIMARY KEY | Stored value |
| `section_id` | `TEXT` | yes | — | PRIMARY KEY | Stored value |
| `spans_seen` | `INTEGER` | yes | `0` | — | Stored value |
| `span_count` | `INTEGER` | yes | `0` | — | Stored value |
| `revealed_at` | `TEXT` | no | — | — | Timestamp (ISO-8601 UTC text) |
| `completed_at` | `TEXT` | no | — | — | Timestamp (ISO-8601 UTC text) |
| `generation_batch_id` | `TEXT` | no | — | — | Application-validated soft reference |
| `updated_at` | `TEXT` | yes | — | — | Timestamp (ISO-8601 UTC text) |
| `completion_cause` | `TEXT` | no | — | — | Stored value |
| `completion_algorithm_version` | `TEXT` | no | — | — | Stored value |

## Relationships and access paths

No SQLite foreign key is declared. Identifier-looking columns are application-validated soft references where applicable; this is common for YAML-owned entities and cross-generation compatibility seams.

Indexes and uniqueness:

- `sqlite_autoindex_reader_section_progress_1` on `extraction_id`, `section_id` (unique).

Database triggers:

- `writer_fence_reader_section_progress_insert` — schema-enforced lifecycle or immutability constraint.
- `writer_fence_reader_section_progress_update` — schema-enforced lifecycle or immutability constraint.

## Who calls it

### Repository access surface

- `Repository._completed_sections()`
- `Repository.carry_reader_section_progress()`
- `Repository.deferred_section_generations()`
- `Repository.delete_source_artifact()`
- `Repository.mark_section_generation()`
- `Repository.reader_section_progress_for()`
- `Repository.reader_section_progress_row()`
- `Repository.swap_section_generation()`
- `Repository.upsert_reader_section_progress()`

### Direct SQL readers

- `src/learnloop/curriculum/path_v3.py`
- `src/learnloop/daily_plan/engine.py`
- `src/learnloop/daily_plan/next_practice.py`
- `src/learnloop/db/stores/data_capture.py`
- `src/learnloop/db/stores/reader.py`
- `src/learnloop/db/stores/source_service.py`
- `src/learnloop/figures/prefetch.py`
- `src/learnloop/instructional/exposure.py`
- `src/learnloop/reader/flow_scaffolds.py`
- `src/learnloop/reader/recap.py`
- `src/learnloop/reader/section_generation.py`

### Direct SQL writers

- `src/learnloop/db/stores/reader.py`

### Upstream callers of the repository access surface

- `src/learnloop/content/pipeline/add_source.py`
- `src/learnloop/content/pipeline/reread.py`
- `src/learnloop/content/sources/source_deletion.py`
- `src/learnloop/daily_plan/reading.py`
- `src/learnloop/reader/part_read.py`
- `src/learnloop/reader/section_generation.py`
- `src/learnloop/source_retrieval/deliverable_path.py`
- `src/learnloop/source_retrieval/reading_paths.py`
- `src/learnloop/source_retrieval/section_coverage.py`
- `src/learnloop_sidecar/handlers/reader.py`
- `src/learnloop_sidecar/section_questions.py`

> [!note] Static-reference boundary
> These lists are evidence from exact table-name SQL and repository-method calls. Dynamic dispatch and higher-level tests may exercise the table without spelling its name.

## Tests that define behavior

- `tests/ad23_contract_helpers.py`
- `tests/ad_ingest_fakes.py`
- `tests/data_capture_codex_rereview_helpers.py`
- `tests/next_practice_helpers.py`
- `tests/reader_section_completion_migration_helpers.py`
- `tests/test_ad1_migration.py`
- `tests/test_ad1_reading_opportunities.py`
- `tests/test_ad23_contract.py`
- `tests/test_ad23_fix_r8.py`
- `tests/test_ad3_reading.py`
- `tests/test_ad_guard.py`
- `tests/test_curriculum_c1_fix_round3.py`
- `tests/test_curriculum_c1_fix_round4.py`
- `tests/test_data_capture_codex_review.py`
- `tests/test_data_capture_landing_review.py`
- `tests/test_followups_batch6_prefetch_decided_once.py`
- `tests/test_reader_ca5_also_in_books.py`
- `tests/test_reader_seen_spans_migration.py`
- `tests/test_reader_topic_question_work_migration.py`
- `tests/test_ro4_codex_review.py`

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
CREATE TABLE reader_section_progress (
  extraction_id TEXT NOT NULL,
  section_id TEXT NOT NULL,
  spans_seen INTEGER NOT NULL DEFAULT 0,
  span_count INTEGER NOT NULL DEFAULT 0,
  revealed_at TEXT,
  completed_at TEXT,
  generation_batch_id TEXT,
  updated_at TEXT NOT NULL, completion_cause TEXT
  CHECK (completion_cause IS NULL OR completion_cause IN ('reached_end', 'learner_said')), completion_algorithm_version TEXT,
  PRIMARY KEY (extraction_id, section_id)
);
```

## Related notes

- [[Database Catalog#Reader|Sibling tables in this family]]
- [[Table Roles#Workflow|workflow policy]]
- [[Rebuild Ownership]]
- [[State and Persistence]]
- [[Vault Lifecycle]]
