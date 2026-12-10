---
title: "queue_state"
status: "current"
doc_version: "1.0"
architecture_version: "post-refactor"
last_verified: "2026-09-23"
aliases:
  - "state.sqlite queue_state"
  - "table queue_state"
table_name: "queue_state"
table_role: "workflow"
functionality_status: "active"
domain_family: "scheduling"
introduced_in: "117_question_promotion_jobs_and_queue_revision.sql"
generated: true
source_paths:
  - "src/learnloop/db/table_roles.py"
  - "migrations/117_question_promotion_jobs_and_queue_revision.sql"
  - "src/learnloop/adaptive_difficulty/column_classes.py"
  - "src/learnloop/adaptive_difficulty/protected_tables.py"
  - "src/learnloop/db/stores/content.py"
  - "src/learnloop/content/authoring/item_authoring.py"
  - "src/learnloop/content/authoring/jobs.py"
  - "src/learnloop/content/pipeline/practice_publication.py"
  - "src/learnloop/content/pipeline/runner.py"
  - "src/learnloop/content/proposals/proposals.py"
tags:
  - "learnloop/database/table"
  - "learnloop/database/role/workflow"
  - "learnloop/status/active"
  - "learnloop/domain/scheduling"
---

# `queue_state`

> [!info] Active
> The table participates in a current persistence, audit, projection, or workflow contract.

## Why it exists

Stores the mutable practice queue head and its workflow position. It lets interrupted or asynchronous work resume without pretending in-flight state is historical evidence. Rows bind `singleton`, `revision`, making the operational relationship explicit. ^table-purpose

> [!quote] Migration design note
> A single durable high-water mark lets Today poll cheaply.  Queue-affecting mutations bump it; the expensive scheduler RPC is called only after change.

It belongs to the **scheduling** navigation family. The family context lives in [[Database Catalog#Scheduling]]. Its persistence behavior follows [[Table Roles#Workflow]].

## Persistence and lifecycle contract

- **Role:** `workflow` — Mutable queue, session, lease, or other in-flight workflow state. It is preserved across rebuilds.
- **Functionality status:** `active`.
- **Introduced by:** `migrations/117_question_promotion_jobs_and_queue_revision.sql`.
- **Schema touched by:** `117_question_promotion_jobs_and_queue_revision.sql`.
- **Rebuild owner:** none; this table is preserved by the rebuild umbrella.

For the distinction between SQLite state and human-authored vault files, see [[State and Persistence]]. For whole-vault creation and opening behavior, see [[Vault Lifecycle]]. ^table-lifecycle

## Columns

| Column | SQLite type | Required | Default | Key | Operational reading |
|---|---|---:|---|---|---|
| `singleton` | `INTEGER` | no | — | PRIMARY KEY | Stored value |
| `revision` | `INTEGER` | yes | `0` | — | Stored value |
| `updated_at` | `TEXT` | yes | — | — | Timestamp (ISO-8601 UTC text) |

## Relationships and access paths

No SQLite foreign key is declared. Identifier-looking columns are application-validated soft references where applicable; this is common for YAML-owned entities and cross-generation compatibility seams.

Indexes and uniqueness:

- No secondary index is declared beyond any rowid/primary-key storage.

## Who calls it

### Repository access surface

- `Repository.bump_queue_revision()`
- `Repository.queue_revision()`

### Direct SQL readers

- `src/learnloop/db/stores/content.py`

### Direct SQL writers

- `src/learnloop/db/stores/content.py`

### Upstream callers of the repository access surface

- `src/learnloop/content/authoring/item_authoring.py`
- `src/learnloop/content/authoring/jobs.py`
- `src/learnloop/content/pipeline/practice_publication.py`
- `src/learnloop/content/pipeline/runner.py`
- `src/learnloop/content/proposals/proposals.py`
- `src/learnloop/diagnosis/probe_remint.py`
- `src/learnloop/diagnosis/text_gaps/actions.py`
- `src/learnloop/diagnosis/text_gaps/jobs.py`
- `src/learnloop/diagnosis/text_gaps/pipeline.py`
- `src/learnloop/instructional/reader_followups.py`
- `src/learnloop/intent/checks.py`
- `src/learnloop/intent/control.py`
- `src/learnloop/intent/deadline.py`
- `src/learnloop/ops/pf_publish.py`
- `src/learnloop/pads/emission.py`
- `src/learnloop/placement/decisions.py`
- `src/learnloop/reader/part_read.py`
- `src/learnloop/source_retrieval/deliverable_path.py`
- `src/learnloop/tutor/promotions.py`
- `src/learnloop_mobile/host.py`

> [!note] Static-reference boundary
> These lists are evidence from exact table-name SQL and repository-method calls. Dynamic dispatch and higher-level tests may exercise the table without spelling its name.

## Tests that define behavior

- `tests/test_migrations.py`
- `tests/test_mobile_host_coexistence.py`
- `tests/test_question_promotions.py`
- `tests/test_secondary_attach.py`
- `tests/test_capture_route_recovery.py`
- `tests/test_daily_plan_build.py`
- `tests/test_first_questions_today.py`
- `tests/test_host_queue_revision.py`
- `tests/test_idle_session_limit.py`
- `tests/test_learner_text_gaps_review.py`
- `tests/test_mobile_handoff.py`
- `tests/test_mobile_jobs.py`
- `tests/test_mobile_rpc.py`
- `tests/test_mobile_two_process.py`
- `tests/test_mobile_v2_plan.py`
- `tests/test_question_promotion_jobs.py`
- `tests/test_queue_revision_after_applying_jobs.py`
- `tests/test_vault_watcher_refresh.py`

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
CREATE TABLE queue_state (
  singleton INTEGER PRIMARY KEY CHECK (singleton = 1),
  revision INTEGER NOT NULL DEFAULT 0,
  updated_at TEXT NOT NULL
);
```

## Related notes

- [[Database Catalog#Scheduling|Sibling tables in this family]]
- [[Table Roles#Workflow|workflow policy]]
- [[Rebuild Ownership]]
- [[State and Persistence]]
- [[Vault Lifecycle]]
