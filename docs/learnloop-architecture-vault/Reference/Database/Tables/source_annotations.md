---
title: "source_annotations"
status: "current"
doc_version: "1.0"
architecture_version: "post-refactor"
last_verified: "2026-09-23"
aliases:
  - "state.sqlite source_annotations"
  - "table source_annotations"
table_name: "source_annotations"
table_role: "raw_ledger"
functionality_status: "active"
domain_family: "sources-and-ingest"
introduced_in: "090_source_annotations.sql"
generated: true
source_paths:
  - "src/learnloop/db/table_roles.py"
  - "migrations/090_source_annotations.sql"
  - "src/learnloop/db/repositories.py"
  - "src/learnloop/db/stores/ink_strokes.py"
  - "src/learnloop/db/stores/reader.py"
  - "src/learnloop/pads/salience.py"
  - "src/learnloop/source_retrieval/vault_notes.py"
  - "src/learnloop_sidecar/check_door_open.py"
  - "src/learnloop_sidecar/handlers/reader.py"
  - "src/learnloop/content/pipeline/reread.py"
  - "src/learnloop/content/sources/source_deletion.py"
  - "src/learnloop/pads/ink.py"
tags:
  - "learnloop/database/table"
  - "learnloop/database/role/raw-ledger"
  - "learnloop/status/active"
  - "learnloop/domain/sources-and-ingest"
---

# `source_annotations`

> [!info] Active
> The table participates in a current persistence, audit, projection, or workflow contract.

## Why it exists

Gives source annotation a stable database identity so canonical-source work can be retried without losing provenance or silently changing its input set. It supplies replay-stable input rather than a disposable cache. Rows bind `source_id`, making the operational relationship explicit. ^table-purpose

It belongs to the **sources and ingest** navigation family. The family context lives in [[Database Catalog#Sources And Ingest]]. Its persistence behavior follows [[Table Roles#Raw Ledger]].

## Persistence and lifecycle contract

- **Role:** `raw_ledger` — Authoritative replay input or mixed authoritative state. The rebuild umbrella preserves it.
- **Functionality status:** `active`.
- **Introduced by:** `migrations/090_source_annotations.sql`.
- **Schema touched by:** `090_source_annotations.sql`, `233_learner_notes_vault_origin.sql`, `277_wb3_reader_workbench_v3_and_adherence.sql`.
- **Rebuild owner:** none; this table is preserved by the rebuild umbrella.

For the distinction between SQLite state and human-authored vault files, see [[State and Persistence]]. For whole-vault creation and opening behavior, see [[Vault Lifecycle]]. ^table-lifecycle

## Columns

| Column | SQLite type | Required | Default | Key | Operational reading |
|---|---|---:|---|---|---|
| `id` | `TEXT` | no | — | PRIMARY KEY | Stored value |
| `source_id` | `TEXT` | yes | — | — | Application-validated soft reference |
| `created_at` | `TEXT` | yes | — | — | Timestamp (ISO-8601 UTC text) |

## Relationships and access paths

No SQLite foreign key is declared. Identifier-looking columns are application-validated soft references where applicable; this is common for YAML-owned entities and cross-generation compatibility seams.

Indexes and uniqueness:

- `idx_source_annotations_source` on `source_id`.
- `sqlite_autoindex_source_annotations_1` on `id` (unique).

## Who calls it

### Repository access surface

- `Repository.annotation_head()`
- `Repository.annotations_for_source()`
- `Repository.capture_local_transaction()`
- `Repository.create_annotation()`
- `Repository.delete_source_artifact()`
- `Repository.standing_annotation_ids()`

### Direct SQL readers

- `src/learnloop/db/repositories.py`
- `src/learnloop/db/stores/ink_strokes.py`
- `src/learnloop/db/stores/reader.py`
- `src/learnloop/pads/salience.py`
- `src/learnloop/source_retrieval/vault_notes.py`

### Direct SQL writers

- `src/learnloop/db/repositories.py`
- `src/learnloop/db/stores/reader.py`

### Upstream callers of the repository access surface

- `src/learnloop/content/pipeline/reread.py`
- `src/learnloop/content/sources/source_deletion.py`
- `src/learnloop/db/stores/reader.py`
- `src/learnloop/pads/ink.py`
- `src/learnloop/pads/salience.py`
- `src/learnloop/passage_union/union.py`
- `src/learnloop/reader/annotations.py`
- `src/learnloop/reader/reader_capture.py`
- `src/learnloop/reader/reader_intent.py`
- `src/learnloop/reader/reader_requests.py`
- `src/learnloop/reader/reader_restoration.py`
- `src/learnloop/reader/source_identity.py`
- `src/learnloop/source_retrieval/vault_notes.py`
- `src/learnloop_sidecar/handlers/passage_union.py`
- `src/learnloop_sidecar/handlers/reader.py`

> [!note] Static-reference boundary
> These lists are evidence from exact table-name SQL and repository-method calls. Dynamic dispatch and higher-level tests may exercise the table without spelling its name.

## Tests that define behavior

- `tests/desk_helpers.py`
- `tests/test_check_open_door_census.py`
- `tests/test_check_view_veil.py`
- `tests/test_daily_rings_reading_synthesis.py`
- `tests/test_menu_protected_material.py`
- `tests/test_mobile_allowlist.py`
- `tests/test_reader_ca6_side_by_side.py`
- `tests/test_reader_capture.py`
- `tests/test_reader_pdf_selection.py`
- `tests/test_reader_rw1b_review.py`
- `tests/test_sidecar_reader_p3.py`
- `tests/test_sidecar_reader_pdf_view.py`
- `tests/test_ad1_reading_opportunities.py`
- `tests/test_annotations.py`
- `tests/test_p3_journeys.py`
- `tests/test_reader_rd8a_ink.py`
- `tests/test_reader_rd8a_transcribe.py`
- `tests/test_reread_safety.py`
- `tests/test_source_deletion.py`
- `tests/test_ux11_html_extraction.py`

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
CREATE TABLE source_annotations (
  id TEXT PRIMARY KEY,
  source_id TEXT NOT NULL,
  created_at TEXT NOT NULL
);
```

## Related notes

- [[Database Catalog#Sources And Ingest|Sibling tables in this family]]
- [[Table Roles#Raw Ledger|raw_ledger policy]]
- [[Rebuild Ownership]]
- [[State and Persistence]]
- [[Vault Lifecycle]]
