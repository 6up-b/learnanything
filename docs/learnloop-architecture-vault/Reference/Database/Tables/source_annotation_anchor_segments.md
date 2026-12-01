---
title: "source_annotation_anchor_segments"
status: "current"
doc_version: "1.0"
architecture_version: "post-refactor"
last_verified: "2026-09-23"
aliases:
  - "state.sqlite source_annotation_anchor_segments"
  - "table source_annotation_anchor_segments"
table_name: "source_annotation_anchor_segments"
table_role: "raw_ledger"
functionality_status: "active"
domain_family: "sources-and-ingest"
introduced_in: "090_source_annotations.sql"
generated: true
source_paths:
  - "src/learnloop/db/table_roles.py"
  - "migrations/090_source_annotations.sql"
  - "src/learnloop/db/stores/reader.py"
  - "src/learnloop/pads/salience.py"
  - "src/learnloop/reader/flow_scaffolds.py"
  - "src/learnloop/source_retrieval/vault_notes.py"
  - "src/learnloop/db/repositories.py"
  - "src/learnloop/reader/annotations.py"
  - "src/learnloop/reader/reader_capture.py"
tags:
  - "learnloop/database/table"
  - "learnloop/database/role/raw-ledger"
  - "learnloop/status/active"
  - "learnloop/domain/sources-and-ingest"
---

# `source_annotation_anchor_segments`

> [!info] Active
> The table participates in a current persistence, audit, projection, or workflow contract.

## Why it exists

Gives source annotation anchor segment a stable database identity so canonical-source work can be retried without losing provenance or silently changing its input set. It supplies replay-stable input rather than a disposable cache. Rows bind `anchor_version_id`, `span_id`, `block_content_hash`, making the operational relationship explicit. ^table-purpose

It belongs to the **sources and ingest** navigation family. The family context lives in [[Database Catalog#Sources And Ingest]]. Its persistence behavior follows [[Table Roles#Raw Ledger]].

## Persistence and lifecycle contract

- **Role:** `raw_ledger` — Authoritative replay input or mixed authoritative state. The rebuild umbrella preserves it.
- **Functionality status:** `active`.
- **Introduced by:** `migrations/090_source_annotations.sql`.
- **Schema touched by:** `090_source_annotations.sql`.
- **Rebuild owner:** none; this table is preserved by the rebuild umbrella.

For the distinction between SQLite state and human-authored vault files, see [[State and Persistence]]. For whole-vault creation and opening behavior, see [[Vault Lifecycle]]. ^table-lifecycle

## Columns

| Column | SQLite type | Required | Default | Key | Operational reading |
|---|---|---:|---|---|---|
| `id` | `TEXT` | no | — | PRIMARY KEY | Stored value |
| `anchor_version_id` | `TEXT` | yes | — | FK → [[Reference/Database/Tables/source_annotation_anchor_versions\|source_annotation_anchor_versions.id]] | Stored value |
| `segment_ordinal` | `INTEGER` | yes | — | — | Stored value |
| `span_id` | `TEXT` | yes | — | — | Application-validated soft reference |
| `block_content_hash` | `TEXT` | yes | — | — | Stored value |
| `codepoint_start` | `INTEGER` | yes | — | — | Stored value |
| `codepoint_end` | `INTEGER` | yes | — | — | Stored value |
| `exact_quote` | `TEXT` | yes | — | — | Stored value |
| `prefix` | `TEXT` | yes | `''` | — | Stored value |
| `suffix` | `TEXT` | yes | `''` | — | Stored value |
| `geometry_json` | `TEXT` | no | — | — | JSON-encoded structured payload |
| `section_path_json` | `TEXT` | yes | `'[]'` | — | JSON-encoded structured payload |
| `neighbor_hashes_json` | `TEXT` | yes | `'[]'` | — | JSON-encoded structured payload |
| `selection_text_hash` | `TEXT` | yes | — | — | Stored value |
| `created_at` | `TEXT` | yes | — | — | Timestamp (ISO-8601 UTC text) |

## Relationships and access paths

Declared SQLite foreign keys:

- `anchor_version_id` → [[Reference/Database/Tables/source_annotation_anchor_versions|`source_annotation_anchor_versions.id`]]; on delete `NO ACTION`, on update `NO ACTION`.

Indexes and uniqueness:

- `sqlite_autoindex_source_annotation_anchor_segments_2` on `anchor_version_id`, `segment_ordinal` (unique).
- `sqlite_autoindex_source_annotation_anchor_segments_1` on `id` (unique).

## Who calls it

### Repository access surface

- `Repository._write_anchor_version()`
- `Repository.annotation_head()`

### Direct SQL readers

- `src/learnloop/db/stores/reader.py`
- `src/learnloop/pads/salience.py`
- `src/learnloop/reader/flow_scaffolds.py`
- `src/learnloop/source_retrieval/vault_notes.py`

### Direct SQL writers

- `src/learnloop/db/stores/reader.py`

### Upstream callers of the repository access surface

- `src/learnloop/db/repositories.py`
- `src/learnloop/db/stores/reader.py`
- `src/learnloop/pads/salience.py`
- `src/learnloop/reader/annotations.py`
- `src/learnloop/reader/reader_capture.py`
- `src/learnloop/reader/reader_intent.py`
- `src/learnloop/reader/reader_requests.py`
- `src/learnloop/reader/source_identity.py`
- `src/learnloop_sidecar/handlers/passage_union.py`
- `src/learnloop_sidecar/handlers/reader.py`

> [!note] Static-reference boundary
> These lists are evidence from exact table-name SQL and repository-method calls. Dynamic dispatch and higher-level tests may exercise the table without spelling its name.

## Tests that define behavior

- `tests/desk_helpers.py`
- `tests/test_annotations.py`
- `tests/test_p3_journeys.py`
- `tests/test_reader_capture.py`
- `tests/test_reader_pdf_selection.py`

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
CREATE TABLE source_annotation_anchor_segments (
  id TEXT PRIMARY KEY,
  anchor_version_id TEXT NOT NULL REFERENCES source_annotation_anchor_versions(id),
  segment_ordinal INTEGER NOT NULL,
  span_id TEXT NOT NULL,
  block_content_hash TEXT NOT NULL,
  codepoint_start INTEGER NOT NULL,
  codepoint_end INTEGER NOT NULL,
  exact_quote TEXT NOT NULL,
  prefix TEXT NOT NULL DEFAULT '',
  suffix TEXT NOT NULL DEFAULT '',
  geometry_json TEXT,
  section_path_json TEXT NOT NULL DEFAULT '[]',
  neighbor_hashes_json TEXT NOT NULL DEFAULT '[]',
  selection_text_hash TEXT NOT NULL,
  created_at TEXT NOT NULL,
  UNIQUE(anchor_version_id, segment_ordinal)
);
```

## Related notes

- [[Database Catalog#Sources And Ingest|Sibling tables in this family]]
- [[Table Roles#Raw Ledger|raw_ledger policy]]
- [[Rebuild Ownership]]
- [[State and Persistence]]
- [[Vault Lifecycle]]
