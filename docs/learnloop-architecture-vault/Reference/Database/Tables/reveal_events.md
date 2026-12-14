---
title: "reveal_events"
status: "current"
doc_version: "1.0"
architecture_version: "post-refactor"
last_verified: "2026-09-23"
aliases:
  - "state.sqlite reveal_events"
  - "table reveal_events"
table_name: "reveal_events"
table_role: "raw_ledger"
functionality_status: "active"
domain_family: "attempts-and-measurement"
introduced_in: "154_reveal_ledger.sql"
generated: true
source_paths:
  - "src/learnloop/db/table_roles.py"
  - "migrations/154_reveal_ledger.sql"
  - "src/learnloop/adaptive_difficulty/column_classes.py"
  - "src/learnloop/adaptive_difficulty/history_card.py"
  - "src/learnloop/adaptive_difficulty/material_view.py"
  - "src/learnloop/adaptive_difficulty/protected_tables.py"
  - "src/learnloop/attempts/attempts.py"
  - "src/learnloop/attempts/check_end_records.py"
  - "src/learnloop/attempts/cold_outcomes.py"
  - "src/learnloop/attempts/coldness_receipt.py"
  - "src/learnloop/attempts/delayed_check_exposure.py"
  - "src/learnloop/attempts/reveal_ledger.py"
  - "src/learnloop/diagnosis/quick_check.py"
  - "src/learnloop/diagnosis/remediation.py"
  - "src/learnloop/intent/inline_administration.py"
tags:
  - "learnloop/database/table"
  - "learnloop/database/role/raw-ledger"
  - "learnloop/status/active"
  - "learnloop/domain/attempts-and-measurement"
---

# `reveal_events`

> [!info] Active
> The table participates in a current persistence, audit, projection, or workflow contract.

## Why it exists

Preserves an append-only chronology of reveal so an attempt can be graded, replayed, and traced back to the evidence that changed learner state. It supplies replay-stable input rather than a disposable cache. Rows bind `practice_item_id`, `learning_object_id`, `remediation_episode_id`, making the operational relationship explicit. ^table-purpose

It belongs to the **attempts and measurement** navigation family. The family context lives in [[Database Catalog#Attempts And Measurement]]. Its persistence behavior follows [[Table Roles#Raw Ledger]].

## Persistence and lifecycle contract

- **Role:** `raw_ledger` — Authoritative replay input or mixed authoritative state. The rebuild umbrella preserves it.
- **Functionality status:** `active`.
- **Introduced by:** `migrations/154_reveal_ledger.sql`.
- **Schema touched by:** `154_reveal_ledger.sql`, `155_observation_admissibility.sql`, `179_answer_display_reveal.sql`, `181_router_decisions.sql`, `210_help_assists.sql`, `270_reader_workbench_inline_checks.sql`, `281_reveal_verdicts.sql`, `285_evidence_order_and_submissions.sql`.
- **Rebuild owner:** none; this table is preserved by the rebuild umbrella.

For the distinction between SQLite state and human-authored vault files, see [[State and Persistence]]. For whole-vault creation and opening behavior, see [[Vault Lifecycle]]. ^table-lifecycle

## Columns

| Column | SQLite type | Required | Default | Key | Operational reading |
|---|---|---:|---|---|---|
| `id` | `TEXT` | no | — | PRIMARY KEY | Stored value |
| `practice_item_id` | `TEXT` | yes | — | — | Application-validated soft reference |
| `learning_object_id` | `TEXT` | no | — | — | Application-validated soft reference |
| `remediation_episode_id` | `TEXT` | no | — | — | Application-validated soft reference |
| `source_kind` | `TEXT` | yes | — | — | Stored value |
| `amount` | `REAL` | yes | — | — | Stored value |
| `basis` | `TEXT` | no | — | — | Stored value |
| `question_event_id` | `TEXT` | no | — | — | Application-validated soft reference |
| `attempt_id` | `TEXT` | no | — | — | Application-validated soft reference |
| `created_at` | `TEXT` | yes | — | — | Timestamp (ISO-8601 UTC text) |
| `evidence_seq` | `INTEGER` | no | — | — | Stored value |

## Relationships and access paths

No SQLite foreign key is declared. Identifier-looking columns are application-validated soft references where applicable; this is common for YAML-owned entities and cross-generation compatibility seams.

Indexes and uniqueness:

- `idx_reveal_events_evidence_seq` on `evidence_seq` (unique).
- `idx_reveal_events_episode` on `remediation_episode_id`.
- `idx_reveal_events_item_created` on `practice_item_id`, `created_at`, `id`.
- `sqlite_autoindex_reveal_events_1` on `id` (unique).

Database triggers:

- `reveal_events_no_delete` — schema-enforced lifecycle or immutability constraint.
- `reveal_events_no_update` — schema-enforced lifecycle or immutability constraint.
- `reveal_events_place_given_once` — schema-enforced lifecycle or immutability constraint.

## Who calls it

### Repository access surface

- `Repository.insert_reveal_event()`
- `Repository.reveal_events()`
- `Repository.reveal_events_for_target()`

### Direct SQL readers

- `src/learnloop/adaptive_difficulty/material_view.py`
- `src/learnloop/attempts/cold_outcomes.py`
- `src/learnloop/attempts/reveal_verdict_job.py`
- `src/learnloop/db/stores/questions.py`
- `src/learnloop/diagnosis/split/card.py`
- `src/learnloop/hints/report.py`
- `src/learnloop/recognition/ledger.py`
- `src/learnloop/router/outcomes.py`
- `src/learnloop/router_objective/picks.py`
- `src/learnloop/router_objective/question_state.py`
- `src/learnloop/serve_eligibility.py`
- `src/learnloop/substrate/intervention_outcomes.py`
- `src/learnloop/teacher/lesson_reply_report.py`
- `src/learnloop/teacher/service.py`
- `src/learnloop_sidecar/handlers/figures.py`
- `src/learnloop_sidecar/lesson_reply_line.py`

### Direct SQL writers

- `src/learnloop/db/stores/questions.py`

### Upstream callers of the repository access surface

- `src/learnloop/attempts/delayed_check_exposure.py`
- `src/learnloop/attempts/reveal_ledger.py`
- `src/learnloop/diagnosis/quick_check.py`
- `src/learnloop/diagnosis/remediation.py`
- `src/learnloop/intent/inline_administration.py`
- `src/learnloop/scheduling/scheduler.py`
- `src/learnloop/serve_eligibility.py`
- `src/learnloop/workbench/compare_methods.py`

> [!note] Static-reference boundary
> These lists are evidence from exact table-name SQL and repository-method calls. Dynamic dispatch and higher-level tests may exercise the table without spelling its name.

## Tests that define behavior

- `tests/ad23_contract_helpers.py`
- `tests/ad23_fakes.py`
- `tests/attempt_facts_helpers.py`
- `tests/attempt_predicate_helpers.py`
- `tests/check_door_helpers.py`
- `tests/evidence_order_migration_helpers.py`
- `tests/figure_build_golden_helpers.py`
- `tests/hint_fakes.py`
- `tests/lesson_steps_ls5_helpers.py`
- `tests/lesson_steps_ls6b_census_helpers.py`
- `tests/ro2_history_protection_helpers.py`
- `tests/router_outcomes_helpers.py`
- `tests/test_ad2_model.py`
- `tests/test_ad_protected_readings.py`
- `tests/test_assessment_hold_readers.py`
- `tests/test_check_delivery.py`
- `tests/test_check_end_records.py`
- `tests/test_check_inputs.py`
- `tests/test_check_view_veil.py`
- `tests/test_coldness_receipt.py`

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
CREATE TABLE "reveal_events" (
  id TEXT PRIMARY KEY,
  practice_item_id TEXT NOT NULL,
  learning_object_id TEXT,
  remediation_episode_id TEXT,
  source_kind TEXT NOT NULL CHECK (
    source_kind IN (
      'tutor_answer',
      'repair_display',
      'guided_redo',
      'source_review',
      'answer_display'
    )
  ),
  amount REAL NOT NULL CHECK (amount >= 0.0 AND amount <= 1.0),
  basis TEXT,
  question_event_id TEXT,
  attempt_id TEXT,
  created_at TEXT NOT NULL
, evidence_seq INTEGER);
```

## Related notes

- [[Database Catalog#Attempts And Measurement|Sibling tables in this family]]
- [[Table Roles#Raw Ledger|raw_ledger policy]]
- [[Rebuild Ownership]]
- [[State and Persistence]]
- [[Vault Lifecycle]]
