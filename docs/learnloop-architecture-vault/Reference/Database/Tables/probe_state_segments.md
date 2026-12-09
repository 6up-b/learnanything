---
title: "probe_state_segments"
status: "current"
doc_version: "1.0"
architecture_version: "post-refactor"
last_verified: "2026-09-23"
aliases:
  - "state.sqlite probe_state_segments"
  - "table probe_state_segments"
table_name: "probe_state_segments"
table_role: "workflow"
functionality_status: "active"
domain_family: "diagnosis"
introduced_in: "028_probe_episodes.sql"
generated: true
source_paths:
  - "src/learnloop/db/table_roles.py"
  - "migrations/028_probe_episodes.sql"
  - "src/learnloop/db/stores/probes.py"
  - "src/learnloop/diagnosis/probe_blocks.py"
  - "src/learnloop/diagnosis/probe_completion.py"
  - "src/learnloop/diagnosis/probe_controls.py"
  - "src/learnloop/diagnosis/probe_episodes.py"
tags:
  - "learnloop/database/table"
  - "learnloop/database/role/workflow"
  - "learnloop/status/active"
  - "learnloop/domain/diagnosis"
---

# `probe_state_segments`

> [!info] Active
> The table participates in a current persistence, audit, projection, or workflow contract.

## Why it exists

Gives probe state segment a stable database identity so diagnostic selection and repair can distinguish competing explanations instead of guessing from a score. It lets interrupted or asynchronous work resume without pretending in-flight state is historical evidence. Rows bind `learning_object_id`, `probe_episode_id`, `opened_by_attempt_id`, making the operational relationship explicit. ^table-purpose

> [!quote] Migration design note
> §5.1 state segments: the event that opens a segment is persisted so replay reconstructs segment boundaries deterministically. Ordered per LO.

It belongs to the **diagnosis** navigation family. The family context lives in [[Database Catalog#Diagnosis]]. Its persistence behavior follows [[Table Roles#Workflow]].

## Persistence and lifecycle contract

- **Role:** `workflow` — Mutable queue, session, lease, or other in-flight workflow state. It is preserved across rebuilds.
- **Functionality status:** `active`.
- **Introduced by:** `migrations/028_probe_episodes.sql`.
- **Schema touched by:** `028_probe_episodes.sql`.
- **Rebuild owner:** none; this table is preserved by the rebuild umbrella.

For the distinction between SQLite state and human-authored vault files, see [[State and Persistence]]. For whole-vault creation and opening behavior, see [[Vault Lifecycle]]. ^table-lifecycle

## Columns

| Column | SQLite type | Required | Default | Key | Operational reading |
|---|---|---:|---|---|---|
| `id` | `TEXT` | no | — | PRIMARY KEY | Stored value |
| `learning_object_id` | `TEXT` | yes | — | — | Application-validated soft reference |
| `probe_episode_id` | `TEXT` | no | — | — | Application-validated soft reference |
| `sequence` | `INTEGER` | yes | — | — | Stored value |
| `reason` | `TEXT` | yes | — | — | Stored value |
| `opened_by_attempt_id` | `TEXT` | no | — | — | Application-validated soft reference |
| `created_at` | `TEXT` | yes | — | — | Timestamp (ISO-8601 UTC text) |

## Relationships and access paths

No SQLite foreign key is declared. Identifier-looking columns are application-validated soft references where applicable; this is common for YAML-owned entities and cross-generation compatibility seams.

Indexes and uniqueness:

- `idx_probe_state_segments_order` on `learning_object_id`, `sequence` (unique).
- `idx_probe_state_segments_lo` on `learning_object_id`, `sequence`.
- `sqlite_autoindex_probe_state_segments_1` on `id` (unique).

## Who calls it

### Repository access surface

- `Repository.open_state_segment()`
- `Repository.state_segments_for_learning_object()`

### Direct SQL readers

- `src/learnloop/db/stores/probes.py`

### Direct SQL writers

- `src/learnloop/db/stores/probes.py`

### Upstream callers of the repository access surface

- `src/learnloop/diagnosis/probe_blocks.py`
- `src/learnloop/diagnosis/probe_completion.py`
- `src/learnloop/diagnosis/probe_controls.py`
- `src/learnloop/diagnosis/probe_episodes.py`

> [!note] Static-reference boundary
> These lists are evidence from exact table-name SQL and repository-method calls. Dynamic dispatch and higher-level tests may exercise the table without spelling its name.

## Tests that define behavior

- `tests/test_probe_router_episode_owner.py`
- `tests/protection_matrix_helpers.py`
- `tests/test_probe_block_end.py`
- `tests/test_probe_block_end_for_answer.py`
- `tests/test_probe_dialogue.py`
- `tests/test_probe_episodes.py`
- `tests/test_sidecar_probe.py`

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
CREATE TABLE probe_state_segments (
  id TEXT PRIMARY KEY,
  learning_object_id TEXT NOT NULL,
  probe_episode_id TEXT,
  sequence INTEGER NOT NULL,
  reason TEXT NOT NULL CHECK (
    reason IN ('episode_entry', 'tutoring_transition', 'feedback_reveal', 'block_end', 'manual')
  ),
  opened_by_attempt_id TEXT,
  created_at TEXT NOT NULL
);
```

## Related notes

- [[Database Catalog#Diagnosis|Sibling tables in this family]]
- [[Table Roles#Workflow|workflow policy]]
- [[Rebuild Ownership]]
- [[State and Persistence]]
- [[Vault Lifecycle]]
