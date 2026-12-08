---
title: "model_call_receipts"
status: "current"
doc_version: "1.0"
architecture_version: "post-refactor"
last_verified: "2026-09-23"
aliases:
  - "state.sqlite model_call_receipts"
  - "table model_call_receipts"
table_name: "model_call_receipts"
table_role: "receipt"
functionality_status: "active"
domain_family: "operations"
introduced_in: "160_model_call_receipts.sql"
generated: true
source_paths:
  - "src/learnloop/db/table_roles.py"
  - "migrations/160_model_call_receipts.sql"
  - "src/learnloop/adaptive_difficulty/column_classes.py"
  - "src/learnloop/adaptive_difficulty/protected_tables.py"
  - "src/learnloop/ai/execution.py"
  - "src/learnloop/cli/receipts.py"
  - "src/learnloop/content/pipeline/add_source.py"
  - "src/learnloop/content/pipeline/wait_detail.py"
  - "src/learnloop/db/stores/ingest_queue.py"
  - "src/learnloop/db/stores/input_captures.py"
  - "src/learnloop/adaptive_difficulty/claims.py"
  - "src/learnloop/attempts/reveal_judgment.py"
  - "src/learnloop/cli/app.py"
  - "src/learnloop/cli/probability_arms.py"
tags:
  - "learnloop/database/table"
  - "learnloop/database/role/receipt"
  - "learnloop/status/active"
  - "learnloop/domain/operations"
---

# `model_call_receipts`

> [!info] Active
> The table participates in a current persistence, audit, projection, or workflow contract.

## Why it exists

Captures each started model operation and physical request, preserving returned text, failures and available provider usage for later cost and quality analysis. It preserves the decision trail and is never cleared by derived-state rebuilds. Rows bind `parent_call_id`, `owner_id`, `provider_response_id`, making the operational relationship explicit. ^table-purpose

> [!quote] Migration design note
> A started receipt survives a process interruption; NULL usage is unknown, never zero cost. Checkpoints contain reusable validated provider work.

It belongs to the **operations** navigation family. The family context lives in [[Database Catalog#Operations]]. Its persistence behavior follows [[Table Roles#Receipt]].

## Persistence and lifecycle contract

- **Role:** `receipt` — Historical audit/decision receipt. It is preserved and never rebuilt.
- **Functionality status:** `active`.
- **Introduced by:** `migrations/160_model_call_receipts.sql`.
- **Schema touched by:** `160_model_call_receipts.sql`, `163_provider_receipt_details.sql`, `165_model_call_budgets.sql`, `175_decider_judgments_and_receipt_labels.sql`, `195_source_service_spend_accounting.sql`, `253_decision_records.sql`, `258_ingest_job_progress.sql`.
- **Rebuild owner:** none; this table is preserved by the rebuild umbrella.

For the distinction between SQLite state and human-authored vault files, see [[State and Persistence]]. For whole-vault creation and opening behavior, see [[Vault Lifecycle]]. ^table-lifecycle

## Columns

| Column | SQLite type | Required | Default | Key | Operational reading |
|---|---|---:|---|---|---|
| `id` | `TEXT` | no | — | PRIMARY KEY | Stored value |
| `parent_call_id` | `TEXT` | no | — | FK → [[Reference/Database/Tables/model_call_receipts\|model_call_receipts.id]] | Stored value |
| `owner_kind` | `TEXT` | yes | — | — | Stored value |
| `owner_id` | `TEXT` | yes | — | — | Application-validated soft reference |
| `purpose` | `TEXT` | yes | — | — | Stored value |
| `provider` | `TEXT` | no | — | — | Stored value |
| `model` | `TEXT` | no | — | — | Stored value |
| `prompt_hash` | `TEXT` | no | — | — | Stored value |
| `schema_hash` | `TEXT` | no | — | — | Stored value |
| `input_text` | `TEXT` | no | — | — | Stored value |
| `schema_json` | `TEXT` | no | — | — | JSON-encoded structured payload |
| `output_text` | `TEXT` | no | — | — | Stored value |
| `status` | `TEXT` | yes | — | — | Stored value |
| `started_at` | `TEXT` | yes | — | — | Timestamp (ISO-8601 UTC text) |
| `finished_at` | `TEXT` | no | — | — | Timestamp (ISO-8601 UTC text) |
| `input_tokens` | `INTEGER` | no | — | — | Stored value |
| `output_tokens` | `INTEGER` | no | — | — | Stored value |
| `cached_input_tokens` | `INTEGER` | no | — | — | Stored value |
| `reasoning_tokens` | `INTEGER` | no | — | — | Stored value |
| `cost` | `REAL` | no | — | — | Stored value |
| `provider_response_id` | `TEXT` | no | — | — | Application-validated soft reference |
| `finish_reason` | `TEXT` | no | — | — | Stored value |
| `error_type` | `TEXT` | no | — | — | Stored value |
| `output_budget_tokens` | `INTEGER` | no | — | — | Stored value |
| `collection_version` | `TEXT` | yes | `'learnloop-events-v1'` | — | Stored value |
| `endpoint` | `TEXT` | no | — | — | Stored value |
| `resolved_model` | `TEXT` | no | — | — | Stored value |
| `cache_write_tokens` | `INTEGER` | no | — | — | Stored value |
| `usage_json` | `TEXT` | no | — | — | JSON-encoded structured payload |
| `budget_json` | `TEXT` | no | — | — | JSON-encoded structured payload |
| `judge` | `TEXT` | no | — | — | Stored value |
| `question_set_version` | `TEXT` | no | — | — | Stored value |
| `state_hash` | `TEXT` | no | — | — | Stored value |
| `trace_id` | `TEXT` | no | — | — | Application-validated soft reference |

## Relationships and access paths

Declared SQLite foreign keys:

- `parent_call_id` → [[Reference/Database/Tables/model_call_receipts|`model_call_receipts.id`]]; on delete `NO ACTION`, on update `NO ACTION`.

Indexes and uniqueness:

- `model_call_receipts_trace` on `trace_id`.
- `idx_model_calls_parent` on `parent_call_id`.
- `idx_model_calls_started` on `started_at`.
- `idx_model_calls_owner` on `owner_kind`, `owner_id`, `started_at`.
- `sqlite_autoindex_model_call_receipts_1` on `id` (unique).

## Who calls it

### Repository access surface

- `Repository.__call__()`
- `Repository.annotate_started_receipt()`
- `Repository.finish_receipt()`
- `Repository.ingest_batch_spend_rows()`
- `Repository.model_call_roots_since()`
- `Repository.model_call_spend_rows()`
- `Repository.model_call_times()`
- `Repository.model_route_receipts()`
- `Repository.record_model_event()`
- `Repository.root_calls()`

### Direct SQL readers

- `src/learnloop/db/stores/ingest_queue.py`
- `src/learnloop/db/stores/input_captures.py`
- `src/learnloop/db/stores/learner_gaps.py`
- `src/learnloop/db/stores/legacy_captures.py`
- `src/learnloop/db/stores/model_calls.py`
- `src/learnloop/db/stores/practice_index.py`
- `src/learnloop/db/stores/provenance.py`
- `src/learnloop/db/stores/source_service.py`
- `src/learnloop/diagnosis/split/legacy_view.py`
- `src/learnloop/diagnosis/split/reports.py`
- `src/learnloop/experiments/contextual_embeddings/records.py`
- `src/learnloop/figures/prefetch_ledger.py`
- `src/learnloop/followup_run/contract_job.py`
- `src/learnloop/hints/map_report.py`
- `src/learnloop/hints/report_adaptive.py`
- `src/learnloop/ops/pf_reports.py`
- `src/learnloop/source_retrieval/passage_cues.py`
- `src/learnloop/source_retrieval/query_student.py`
- `src/learnloop/source_retrieval/timing.py`
- `src/learnloop/substrate/data_quality.py`
- `src/learnloop/substrate/model_usage.py`
- `src/learnloop/teacher/compaction.py`
- `src/learnloop/teacher/paid_work.py`
- `src/learnloop/why/reader.py`
- `src/learnloop/why/reconstructed.py`
- `src/learnloop/workbench/check.py`

### Direct SQL writers

- `src/learnloop/db/stores/model_calls.py`

### Upstream callers of the repository access surface

- `src/learnloop/adaptive_difficulty/claims.py`
- `src/learnloop/ai/execution.py`
- `src/learnloop/attempts/reveal_judgment.py`
- `src/learnloop/cli/app.py`
- `src/learnloop/cli/probability_arms.py`
- `src/learnloop/cli/receipts.py`
- `src/learnloop/content/authoring/source_exercise_import.py`
- `src/learnloop/content/facet_identity/judge.py`
- `src/learnloop/content/pipeline/add_source.py`
- `src/learnloop/content/pipeline/wait_detail.py`
- `src/learnloop/content/synthesis/graph_nomination.py`
- `src/learnloop/content/synthesis/jobs.py`
- `src/learnloop/daily_plan/router_runtime.py`
- `src/learnloop/decider_judgments.py`
- `src/learnloop/diagnosis/offline_review/runner.py`
- `src/learnloop/diagnosis/recurrence/benchmarks.py`
- `src/learnloop/diagnosis/recurrence/judging.py`
- `src/learnloop/diagnosis/split/jobs.py`
- `src/learnloop/field/classification.py`
- `src/learnloop/field/probability_prep.py`

> [!note] Static-reference boundary
> These lists are evidence from exact table-name SQL and repository-method calls. Dynamic dispatch and higher-level tests may exercise the table without spelling its name.

## Tests that define behavior

- `tests/approach_map_fakes.py`
- `tests/decision_records_migration_helpers.py`
- `tests/figure_build_golden_helpers.py`
- `tests/figures_prefetch_helpers.py`
- `tests/hint_fakes.py`
- `tests/identity_pins_helpers.py`
- `tests/instruct_handoff_ih0_helpers.py`
- `tests/lesson_steps_ls4_helpers.py`
- `tests/path_contract_helpers.py`
- `tests/reader_passage_check_helpers.py`
- `tests/summary_contract_helpers.py`
- `tests/test_ad1_codex_review_fixes.py`
- `tests/test_ad1_fix_round4.py`
- `tests/test_ad1_fix_round7.py`
- `tests/test_ad1_fix_round8.py`
- `tests/test_ad1_send_guard.py`
- `tests/test_ad23_migration.py`
- `tests/test_ad_guard.py`
- `tests/test_ad_protected_tables.py`
- `tests/test_ai_compare.py`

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
CREATE TABLE model_call_receipts (
  id TEXT PRIMARY KEY,
  parent_call_id TEXT REFERENCES model_call_receipts(id),
  owner_kind TEXT NOT NULL,
  owner_id TEXT NOT NULL,
  purpose TEXT NOT NULL,
  provider TEXT,
  model TEXT,
  prompt_hash TEXT,
  schema_hash TEXT,
  input_text TEXT,
  schema_json TEXT,
  output_text TEXT,
  status TEXT NOT NULL CHECK(status IN ('started','completed','failed','interrupted','truncated')),
  started_at TEXT NOT NULL,
  finished_at TEXT,
  input_tokens INTEGER,
  output_tokens INTEGER,
  cached_input_tokens INTEGER,
  reasoning_tokens INTEGER,
  cost REAL,
  provider_response_id TEXT,
  finish_reason TEXT,
  error_type TEXT,
  output_budget_tokens INTEGER,
  collection_version TEXT NOT NULL DEFAULT 'learnloop-events-v1'
, endpoint TEXT, resolved_model TEXT, cache_write_tokens INTEGER, usage_json TEXT, budget_json TEXT, judge TEXT
  CHECK(judge IS NULL OR judge IN ('decider', 'llm')), question_set_version TEXT, state_hash TEXT, trace_id TEXT);
```

## Related notes

- [[Database Catalog#Operations|Sibling tables in this family]]
- [[Table Roles#Receipt|receipt policy]]
- [[Rebuild Ownership]]
- [[State and Persistence]]
- [[Vault Lifecycle]]
