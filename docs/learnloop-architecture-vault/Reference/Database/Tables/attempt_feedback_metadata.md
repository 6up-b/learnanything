---
title: "attempt_feedback_metadata"
status: "current"
doc_version: "1.0"
architecture_version: "post-refactor"
last_verified: "2026-09-23"
aliases:
  - "state.sqlite attempt_feedback_metadata"
  - "table attempt_feedback_metadata"
table_name: "attempt_feedback_metadata"
table_role: "raw_ledger"
functionality_status: "active"
domain_family: "attempts-and-measurement"
introduced_in: "005_attempt_feedback_metadata.sql"
generated: true
source_paths:
  - "src/learnloop/db/table_roles.py"
  - "migrations/005_attempt_feedback_metadata.sql"
  - "src/learnloop/attempts/attempts.py"
  - "src/learnloop/attempts/coldness_receipt.py"
  - "src/learnloop/db/stores/attempts.py"
  - "src/learnloop/diagnosis/offline_review/report.py"
  - "src/learnloop/diagnosis/offline_review/runner.py"
  - "src/learnloop/diagnosis/split/history.py"
  - "src/learnloop/diagnosis/split/legacy_view.py"
  - "src/learnloop/attempts/post_attempt.py"
  - "src/learnloop/attempts/replay_reading.py"
tags:
  - "learnloop/database/table"
  - "learnloop/database/role/raw-ledger"
  - "learnloop/status/active"
  - "learnloop/domain/attempts-and-measurement"
---

# `attempt_feedback_metadata`

> [!info] Active
> The table participates in a current persistence, audit, projection, or workflow contract.

## Why it exists

Gives attempt feedback metadata a stable database identity so an attempt can be graded, replayed, and traced back to the evidence that changed learner state. It supplies replay-stable input rather than a disposable cache. Rows bind `attempt_id`, `agent_run_id`, `fallback_reason`, making the operational relationship explicit. ^table-purpose

It belongs to the **attempts and measurement** navigation family. The family context lives in [[Database Catalog#Attempts And Measurement]]. Its persistence behavior follows [[Table Roles#Raw Ledger]].

## Persistence and lifecycle contract

- **Role:** `raw_ledger` — Authoritative replay input or mixed authoritative state. The rebuild umbrella preserves it.
- **Functionality status:** `active`.
- **Introduced by:** `migrations/005_attempt_feedback_metadata.sql`.
- **Schema touched by:** `005_attempt_feedback_metadata.sql`, `006_ai_provider_metadata.sql`, `010_scheduler_training_logs.sql`, `111_deterministic_grading_source.sql`, `151_cold_measurement_opportunities.sql`.
- **Rebuild owner:** none; this table is preserved by the rebuild umbrella.

For the distinction between SQLite state and human-authored vault files, see [[State and Persistence]]. For whole-vault creation and opening behavior, see [[Vault Lifecycle]]. ^table-lifecycle

## Columns

| Column | SQLite type | Required | Default | Key | Operational reading |
|---|---|---:|---|---|---|
| `attempt_id` | `TEXT` | no | — | PRIMARY KEY; FK → [[Reference/Database/Tables/practice_attempts\|practice_attempts.id]] | Stored value |
| `grading_source` | `TEXT` | yes | — | — | Stored value |
| `fallback_reason` | `TEXT` | no | — | — | Stored value |
| `agent_run_id` | `TEXT` | no | — | FK → [[Reference/Database/Tables/agent_runs\|agent_runs.id]] | Stored value |
| `fatal_errors_json` | `TEXT` | yes | `'[]'` | — | JSON-encoded structured payload |
| `feedback_md` | `TEXT` | no | — | — | Stored value |
| `repair_suggestions_json` | `TEXT` | yes | `'[]'` | — | JSON-encoded structured payload |
| `created_at` | `TEXT` | yes | — | — | Timestamp (ISO-8601 UTC text) |
| `updated_at` | `TEXT` | yes | — | — | Timestamp (ISO-8601 UTC text) |
| `shown_count` | `INTEGER` | yes | `0` | — | Stored value |
| `first_shown_at` | `TEXT` | no | — | — | Timestamp (ISO-8601 UTC text) |
| `last_shown_at` | `TEXT` | no | — | — | Timestamp (ISO-8601 UTC text) |

## Relationships and access paths

Declared SQLite foreign keys:

- `agent_run_id` → [[Reference/Database/Tables/agent_runs|`agent_runs.id`]]; on delete `NO ACTION`, on update `NO ACTION`.
- `attempt_id` → [[Reference/Database/Tables/practice_attempts|`practice_attempts.id`]]; on delete `CASCADE`, on update `NO ACTION`.

Indexes and uniqueness:

- `idx_attempt_feedback_metadata_last_shown` on `last_shown_at`, `attempt_id`.
- `sqlite_autoindex_attempt_feedback_metadata_1` on `attempt_id` (unique).

## Who calls it

### Repository access surface

- `Repository.attempts_with_feedback_shown_between()`
- `Repository.raw_attempt_feedback_metadata()`
- `Repository.record_feedback_shown()`
- `Repository.upsert_attempt_feedback_metadata()`

### Direct SQL readers

- `src/learnloop/db/stores/attempts.py`
- `src/learnloop/diagnosis/offline_review/report.py`
- `src/learnloop/diagnosis/offline_review/runner.py`
- `src/learnloop/diagnosis/split/history.py`

### Direct SQL writers

- `src/learnloop/db/stores/attempts.py`

### Upstream callers of the repository access surface

- `src/learnloop/attempts/attempts.py`
- `src/learnloop/attempts/coldness_receipt.py`
- `src/learnloop/attempts/post_attempt.py`
- `src/learnloop/attempts/replay_reading.py`
- `src/learnloop/db/stores/attempts.py`
- `src/learnloop/diagnosis/split/legacy_view.py`
- `src/learnloop/diagnosis/split/live.py`
- `src/learnloop_sidecar/handlers/feedback.py`

> [!note] Static-reference boundary
> These lists are evidence from exact table-name SQL and repository-method calls. Dynamic dispatch and higher-level tests may exercise the table without spelling its name.

## Tests that define behavior

- `tests/causal_p2_acceptance_helpers.py`
- `tests/test_causal_p2_acceptance.py`
- `tests/test_codex_transport_retired.py`
- `tests/test_coldness_receipt.py`
- `tests/test_joint_grading_builder.py`
- `tests/test_migrations.py`
- `tests/test_sim_teach_back.py`
- `tests/test_assessment_hold_readers.py`
- `tests/test_causal_attribution_p1.py`
- `tests/test_deferred_regrade.py`
- `tests/test_diagnosis_pipeline.py`
- `tests/test_diagnosis_replay.py`
- `tests/test_facet_diagnostics_v03.py`
- `tests/test_reveal_ledger.py`
- `tests/test_scoreboard.py`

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
CREATE TABLE "attempt_feedback_metadata" (
  attempt_id TEXT PRIMARY KEY REFERENCES practice_attempts(id) ON DELETE CASCADE,
  grading_source TEXT NOT NULL CHECK (grading_source IN ('ai', 'codex', 'self', 'deterministic')),
  fallback_reason TEXT,
  agent_run_id TEXT REFERENCES agent_runs(id),
  fatal_errors_json TEXT NOT NULL DEFAULT '[]',
  feedback_md TEXT,
  repair_suggestions_json TEXT NOT NULL DEFAULT '[]',
  created_at TEXT NOT NULL,
  updated_at TEXT NOT NULL,
  shown_count INTEGER NOT NULL DEFAULT 0 CHECK (shown_count >= 0),
  first_shown_at TEXT,
  last_shown_at TEXT
);
```

## Related notes

- [[Database Catalog#Attempts And Measurement|Sibling tables in this family]]
- [[Table Roles#Raw Ledger|raw_ledger policy]]
- [[Rebuild Ownership]]
- [[State and Persistence]]
- [[Vault Lifecycle]]
