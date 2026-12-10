---
title: "evidence_submissions"
status: "current"
doc_version: "1.0"
architecture_version: "post-refactor"
last_verified: "2026-09-23"
aliases:
  - "state.sqlite evidence_submissions"
  - "table evidence_submissions"
table_name: "evidence_submissions"
table_role: "raw_ledger"
functionality_status: "active"
domain_family: "operations"
introduced_in: "285_evidence_order_and_submissions.sql"
generated: true
source_paths:
  - "src/learnloop/db/table_roles.py"
  - "migrations/285_evidence_order_and_submissions.sql"
  - "src/learnloop/attempts/evidence_capture.py"
  - "src/learnloop/db/evidence_order.py"
  - "src/learnloop/db/stores/evidence_submissions.py"
  - "src/learnloop/db/writer_fence.py"
tags:
  - "learnloop/database/table"
  - "learnloop/database/role/raw-ledger"
  - "learnloop/status/active"
  - "learnloop/domain/operations"
---

# `evidence_submissions`

> [!info] Active
> The table participates in a current persistence, audit, projection, or workflow contract.

## Why it exists

Gives evidence submission a stable database identity so maintenance and optional operational work remains inspectable without becoming learner-state authority. It supplies replay-stable input rather than a disposable cache. Rows bind `practice_item_id`, `learning_object_id`, `session_id`, making the operational relationship explicit. ^table-purpose

It belongs to the **operations** navigation family. The family context lives in [[Database Catalog#Operations]]. Its persistence behavior follows [[Table Roles#Raw Ledger]].

## Persistence and lifecycle contract

- **Role:** `raw_ledger` — Authoritative replay input or mixed authoritative state. The rebuild umbrella preserves it.
- **Functionality status:** `active`.
- **Introduced by:** `migrations/285_evidence_order_and_submissions.sql`.
- **Schema touched by:** `285_evidence_order_and_submissions.sql`.
- **Rebuild owner:** none; this table is preserved by the rebuild umbrella.

For the distinction between SQLite state and human-authored vault files, see [[State and Persistence]]. For whole-vault creation and opening behavior, see [[Vault Lifecycle]]. ^table-lifecycle

## Columns

| Column | SQLite type | Required | Default | Key | Operational reading |
|---|---|---:|---|---|---|
| `id` | `TEXT` | yes | — | PRIMARY KEY | Stored value |
| `source` | `TEXT` | yes | — | — | Stored value |
| `submission_key` | `TEXT` | yes | — | — | Stored value |
| `keyed` | `INTEGER` | yes | — | — | Stored value |
| `practice_item_id` | `TEXT` | no | — | — | Application-validated soft reference |
| `learning_object_id` | `TEXT` | no | — | — | Application-validated soft reference |
| `session_id` | `TEXT` | no | — | — | Application-validated soft reference |
| `owner_kind` | `TEXT` | yes | — | — | Stored value |
| `payload_version` | `TEXT` | yes | — | — | Stored value |
| `payload_json` | `TEXT` | yes | — | — | JSON-encoded structured payload |
| `binding_json` | `TEXT` | yes | — | — | JSON-encoded structured payload |
| `revision_hash` | `TEXT` | yes | — | — | Stored value |
| `help_json` | `TEXT` | yes | — | — | JSON-encoded structured payload |
| `help_row_count` | `INTEGER` | yes | — | — | Stored value |
| `measurement_key` | `TEXT` | no | — | — | Stored value |
| `measurement_json` | `TEXT` | yes | — | — | JSON-encoded structured payload |
| `capture_version` | `TEXT` | yes | — | — | Stored value |
| `interpretation` | `TEXT` | yes | — | — | Stored value |
| `algorithm_version` | `TEXT` | yes | — | — | Stored value |
| `exposure_cutoff` | `INTEGER` | yes | — | — | Stored value |
| `verdict_watermark` | `INTEGER` | yes | — | — | Stored value |
| `frontier_cutoff` | `INTEGER` | no | — | — | Stored value |
| `legacy_position_anchor` | `INTEGER` | no | — | — | Stored value |
| `time_anchor_attempt_id` | `TEXT` | no | — | — | Application-validated soft reference |
| `time_anchor_at` | `TEXT` | no | — | — | Timestamp (ISO-8601 UTC text) |
| `last_attempt_id` | `TEXT` | no | — | — | Application-validated soft reference |
| `last_attempt_at` | `TEXT` | no | — | — | Timestamp (ISO-8601 UTC text) |
| `anchors_json` | `TEXT` | yes | — | — | JSON-encoded structured payload |
| `finalized_at` | `TEXT` | yes | — | — | Timestamp (ISO-8601 UTC text) |

## Relationships and access paths

No SQLite foreign key is declared. Identifier-looking columns are application-validated soft references where applicable; this is common for YAML-owned entities and cross-generation compatibility seams.

Indexes and uniqueness:

- `idx_evidence_submissions_measurement` on `measurement_key`.
- `idx_evidence_submissions_item` on `practice_item_id`, `exposure_cutoff`.
- `idx_evidence_submissions_cutoff` on `exposure_cutoff`.
- `sqlite_autoindex_evidence_submissions_2` on `source`, `submission_key`, `revision_hash` (unique).
- `sqlite_autoindex_evidence_submissions_1` on `id` (unique).

Database triggers:

- `evidence_submissions_no_delete` — schema-enforced lifecycle or immutability constraint.
- `evidence_submissions_no_replace` — schema-enforced lifecycle or immutability constraint.
- `evidence_submissions_no_update` — schema-enforced lifecycle or immutability constraint.
- `writer_fence_evidence_submissions_insert` — schema-enforced lifecycle or immutability constraint.

## Who calls it

### Repository access surface

None found by exact static reference scan.

### Direct SQL readers

- `src/learnloop/db/evidence_order.py`

### Direct SQL writers

None found by exact static reference scan.

### Upstream callers of the repository access surface

None found by exact static reference scan.

> [!note] Static-reference boundary
> These lists are evidence from exact table-name SQL and repository-method calls. Dynamic dispatch and higher-level tests may exercise the table without spelling its name.

## Tests that define behavior

- `tests/evidence_order_migration_helpers.py`
- `tests/evidence_shadow_helpers.py`
- `tests/lesson_steps_ls6b_census_helpers.py`
- `tests/lesson_steps_ls6b_helpers.py`
- `tests/test_architecture.py`
- `tests/test_lesson_steps_ls6b_capture.py`
- `tests/test_lesson_steps_ls6b_census.py`
- `tests/test_lesson_steps_ls6b_inertness.py`
- `tests/test_lesson_steps_ls6b_order.py`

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
CREATE TABLE evidence_submissions (
  id TEXT PRIMARY KEY NOT NULL,
  source TEXT NOT NULL CHECK (source IN ('practice_door', 'self_grade_freeze', 'exam_answer', 'teach_back_close',
    'lesson_check_answer', 'lesson_probe_answer', 'eliciting_response', 'historical')),
  submission_key TEXT NOT NULL,
  keyed INTEGER NOT NULL CHECK (keyed IN (0, 1)),
  practice_item_id TEXT,
  learning_object_id TEXT,
  session_id TEXT,
  owner_kind TEXT NOT NULL CHECK (owner_kind IN ('attempt', 'causal_report')),
  payload_version TEXT NOT NULL,
  payload_json TEXT NOT NULL CHECK (json_valid(payload_json) AND json_type(payload_json) = 'object'),
  binding_json TEXT NOT NULL CHECK (json_valid(binding_json) AND json_type(binding_json) = 'object'),
  revision_hash TEXT NOT NULL,
  help_json TEXT NOT NULL CHECK (json_valid(help_json) AND json_type(help_json) = 'object'),
  help_row_count INTEGER NOT NULL CHECK (help_row_count >= 0),
  measurement_key TEXT,
  measurement_json TEXT NOT NULL CHECK (json_valid(measurement_json) AND json_type(measurement_json) = 'object'),
  capture_version TEXT NOT NULL,
  interpretation TEXT NOT NULL CHECK (interpretation IN ('legacy', 'submit_order', 'historical')),
  algorithm_version TEXT NOT NULL,
  exposure_cutoff INTEGER NOT NULL CHECK (exposure_cutoff >= 0),
  verdict_watermark INTEGER NOT NULL CHECK (verdict_watermark >= 0),
  frontier_cutoff INTEGER CHECK (frontier_cutoff IS NULL OR frontier_cutoff >= 0),
  legacy_position_anchor INTEGER CHECK (legacy_position_anchor IS NULL OR legacy_position_anchor >= 0),
  time_anchor_attempt_id TEXT,
  time_anchor_at TEXT,
  last_attempt_id TEXT,
  last_attempt_at TEXT,
  anchors_json TEXT NOT NULL CHECK (json_valid(anchors_json) AND json_type(anchors_json) = 'object'),
  finalized_at TEXT NOT NULL,
  UNIQUE (source, submission_key, revision_hash),
  CHECK ((time_anchor_attempt_id IS NULL) = (time_anchor_at IS NULL)),
  CHECK ((last_attempt_id IS NULL) = (last_attempt_at IS NULL))
);
```

## Related notes

- [[Database Catalog#Operations|Sibling tables in this family]]
- [[Table Roles#Raw Ledger|raw_ledger policy]]
- [[Rebuild Ownership]]
- [[State and Persistence]]
- [[Vault Lifecycle]]
