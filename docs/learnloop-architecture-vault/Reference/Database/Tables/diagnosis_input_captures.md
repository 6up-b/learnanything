---
title: "diagnosis_input_captures"
status: "current"
doc_version: "1.0"
architecture_version: "post-refactor"
last_verified: "2026-09-23"
aliases:
  - "state.sqlite diagnosis_input_captures"
  - "table diagnosis_input_captures"
table_name: "diagnosis_input_captures"
table_role: "raw_ledger"
functionality_status: "active"
domain_family: "operations"
introduced_in: "279_diagnosis_input_captures.sql"
generated: true
source_paths:
  - "src/learnloop/db/table_roles.py"
  - "migrations/279_diagnosis_input_captures.sql"
  - "src/learnloop/adaptive_difficulty/column_classes.py"
  - "src/learnloop/adaptive_difficulty/protected_tables.py"
  - "src/learnloop/db/stores/input_captures.py"
  - "src/learnloop/db/stores/legacy_captures.py"
  - "src/learnloop/db/stores/write_provenance.py"
  - "src/learnloop/db/writer_fence.py"
  - "src/learnloop/ops/doctor.py"
tags:
  - "learnloop/database/table"
  - "learnloop/database/role/raw-ledger"
  - "learnloop/status/active"
  - "learnloop/domain/operations"
---

# `diagnosis_input_captures`

> [!info] Active
> The table participates in a current persistence, audit, projection, or workflow contract.

## Why it exists

Gives diagnosis input capture a stable database identity so maintenance and optional operational work remains inspectable without becoming learner-state authority. It supplies replay-stable input rather than a disposable cache. Rows bind `owner_id`, `owner_kind`, `algorithm_version`, making the operational relationship explicit. ^table-purpose

> [!quote] Migration design note
> Context evidence is authoritative input, not a projection. Historical reconstruction belongs to activation.

It belongs to the **operations** navigation family. The family context lives in [[Database Catalog#Operations]]. Its persistence behavior follows [[Table Roles#Raw Ledger]].

## Persistence and lifecycle contract

- **Role:** `raw_ledger` — Authoritative replay input or mixed authoritative state. The rebuild umbrella preserves it.
- **Functionality status:** `active`.
- **Introduced by:** `migrations/279_diagnosis_input_captures.sql`.
- **Schema touched by:** `279_diagnosis_input_captures.sql`.
- **Rebuild owner:** none; this table is preserved by the rebuild umbrella.

For the distinction between SQLite state and human-authored vault files, see [[State and Persistence]]. For whole-vault creation and opening behavior, see [[Vault Lifecycle]]. ^table-lifecycle

## Columns

| Column | SQLite type | Required | Default | Key | Operational reading |
|---|---|---:|---|---|---|
| `id` | `TEXT` | yes | — | PRIMARY KEY | Stored value |
| `owner_kind` | `TEXT` | yes | — | — | Stored value |
| `owner_id` | `TEXT` | yes | — | — | Application-validated soft reference |
| `owner_revision` | `TEXT` | yes | — | — | Stored value |
| `purpose` | `TEXT` | yes | — | — | Stored value |
| `basis` | `TEXT` | yes | — | — | Stored value |
| `algorithm_version` | `TEXT` | yes | — | — | Stored value |
| `capture_version` | `TEXT` | yes | — | — | Stored value |
| `builder_version` | `TEXT` | yes | — | — | Stored value |
| `prompt_version` | `TEXT` | yes | — | — | Stored value |
| `cutoff_json` | `TEXT` | yes | — | — | JSON-encoded structured payload |
| `fragments_json` | `TEXT` | yes | — | — | JSON-encoded structured payload |
| `dependencies_json` | `TEXT` | yes | — | — | JSON-encoded structured payload |
| `record_json` | `TEXT` | yes | — | — | JSON-encoded structured payload |
| `rendering_json` | `TEXT` | yes | — | — | JSON-encoded structured payload |
| `semantic_hash` | `TEXT` | yes | — | — | Stored value |
| `recorded_at` | `TEXT` | yes | — | — | Timestamp (ISO-8601 UTC text) |

## Relationships and access paths

No SQLite foreign key is declared. Identifier-looking columns are application-validated soft references where applicable; this is common for YAML-owned entities and cross-generation compatibility seams.

Indexes and uniqueness:

- `sqlite_autoindex_diagnosis_input_captures_2` on `owner_kind`, `owner_id`, `owner_revision`, `purpose`, `semantic_hash` (unique).
- `sqlite_autoindex_diagnosis_input_captures_1` on `id` (unique).

Database triggers:

- `diagnosis_input_captures_no_delete` — schema-enforced lifecycle or immutability constraint.
- `diagnosis_input_captures_no_replace` — schema-enforced lifecycle or immutability constraint.
- `diagnosis_input_captures_no_update` — schema-enforced lifecycle or immutability constraint.
- `writer_fence_diagnosis_input_captures_insert` — schema-enforced lifecycle or immutability constraint.

## Who calls it

### Repository access surface

None found by exact static reference scan.

### Direct SQL readers

- `src/learnloop/db/stores/input_captures.py`
- `src/learnloop/db/stores/legacy_captures.py`

### Direct SQL writers

- `src/learnloop/db/stores/input_captures.py`

### Upstream callers of the repository access surface

None found by exact static reference scan.

> [!note] Static-reference boundary
> These lists are evidence from exact table-name SQL and repository-method calls. Dynamic dispatch and higher-level tests may exercise the table without spelling its name.

## Tests that define behavior

- `tests/identity_pins_helpers.py`
- `tests/input_capture_migration_helpers.py`
- `tests/test_capture_copies.py`
- `tests/test_capture_payload_states.py`
- `tests/test_capture_tag_activation.py`
- `tests/test_gap_drafter_capture.py`
- `tests/test_gap_reader_capture.py`
- `tests/test_grading_capture.py`
- `tests/test_hint_feedback_texts.py`
- `tests/test_input_capture_context.py`
- `tests/test_input_capture_migration.py`
- `tests/test_input_capture_rebuild.py`
- `tests/test_input_capture_store.py`
- `tests/test_legacy_capture_certification.py`
- `tests/test_notes_as_learner_text.py`
- `tests/test_offline_grading_capture.py`
- `tests/test_reader_formative_texts.py`
- `tests/test_regrade_paid_recovery.py`
- `tests/test_rejected_grade_retry.py`
- `tests/test_split_diagnosis_capture.py`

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
CREATE TABLE diagnosis_input_captures (
 id TEXT PRIMARY KEY NOT NULL,
 owner_kind TEXT NOT NULL,
 owner_id TEXT NOT NULL,
 owner_revision TEXT NOT NULL,
 purpose TEXT NOT NULL,
 basis TEXT NOT NULL CHECK (basis IN ('captured_at_context_build', 'legacy_reconstructed', 'no_context_recorded')),
 algorithm_version TEXT NOT NULL,
 capture_version TEXT NOT NULL,
 builder_version TEXT NOT NULL,
 prompt_version TEXT NOT NULL,
 cutoff_json TEXT NOT NULL CHECK (json_valid(cutoff_json)),
 fragments_json TEXT NOT NULL CHECK (json_valid(fragments_json)),
 dependencies_json TEXT NOT NULL CHECK (json_valid(dependencies_json)),
 record_json TEXT NOT NULL CHECK (json_valid(record_json)),
 rendering_json TEXT NOT NULL CHECK (json_valid(rendering_json)),
 semantic_hash TEXT NOT NULL,
 recorded_at TEXT NOT NULL,
 UNIQUE (owner_kind, owner_id, owner_revision, purpose, semantic_hash)
);
```

## Related notes

- [[Database Catalog#Operations|Sibling tables in this family]]
- [[Table Roles#Raw Ledger|raw_ledger policy]]
- [[Rebuild Ownership]]
- [[State and Persistence]]
- [[Vault Lifecycle]]
