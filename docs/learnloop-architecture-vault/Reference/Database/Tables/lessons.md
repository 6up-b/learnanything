---
title: "lessons"
status: "current"
doc_version: "1.0"
architecture_version: "post-refactor"
last_verified: "2026-09-23"
aliases:
  - "state.sqlite lessons"
  - "table lessons"
table_name: "lessons"
table_role: "raw_ledger"
functionality_status: "active"
domain_family: "operations"
introduced_in: "234_teacher_lessons.sql"
generated: true
source_paths:
  - "src/learnloop/db/table_roles.py"
  - "migrations/234_teacher_lessons.sql"
  - "src/learnloop/adaptive_difficulty/arms.py"
  - "src/learnloop/adaptive_difficulty/column_classes.py"
  - "src/learnloop/adaptive_difficulty/dose_report.py"
  - "src/learnloop/adaptive_difficulty/history_card.py"
  - "src/learnloop/adaptive_difficulty/lessons.py"
  - "src/learnloop/adaptive_difficulty/material_view.py"
  - "src/learnloop/adaptive_difficulty/protected_tables.py"
  - "src/learnloop/adaptive_difficulty/readiness.py"
tags:
  - "learnloop/database/table"
  - "learnloop/database/role/raw-ledger"
  - "learnloop/status/active"
  - "learnloop/domain/operations"
---

# `lessons`

> [!info] Active
> The table participates in a current persistence, audit, projection, or workflow contract.

## Why it exists

Gives lesson a stable database identity so maintenance and optional operational work remains inspectable without becoming learner-state authority. It supplies replay-stable input rather than a disposable cache. Rows bind `doctrine_version`, `brief_version`, `algorithm_version`, making the operational relationship explicit. ^table-purpose

It belongs to the **operations** navigation family. The family context lives in [[Database Catalog#Operations]]. Its persistence behavior follows [[Table Roles#Raw Ledger]].

## Persistence and lifecycle contract

- **Role:** `raw_ledger` — Authoritative replay input or mixed authoritative state. The rebuild umbrella preserves it.
- **Functionality status:** `active`.
- **Introduced by:** `migrations/234_teacher_lessons.sql`.
- **Schema touched by:** `234_teacher_lessons.sql`, `236_router_lesson_suggestions.sql`, `247_lesson_episodes.sql`, `279_teacher_te6_delayed_generated.sql`, `282_lesson_partial_receipts.sql`, `283_lesson_inputs.sql`, `284_lesson_boundary_debts_and_cold_outcomes.sql`.
- **Rebuild owner:** none; this table is preserved by the rebuild umbrella.

For the distinction between SQLite state and human-authored vault files, see [[State and Persistence]]. For whole-vault creation and opening behavior, see [[Vault Lifecycle]]. ^table-lifecycle

## Columns

| Column | SQLite type | Required | Default | Key | Operational reading |
|---|---|---:|---|---|---|
| `id` | `TEXT` | no | — | PRIMARY KEY | Stored value |
| `driver` | `TEXT` | yes | — | — | Stored value |
| `origin` | `TEXT` | yes | — | — | Stored value |
| `origin_ref` | `TEXT` | no | — | — | Stored value |
| `entry` | `TEXT` | yes | — | — | Stored value |
| `goal_text` | `TEXT` | yes | — | — | Stored value |
| `goal_json` | `TEXT` | yes | — | — | JSON-encoded structured payload |
| `learning_object_ids_json` | `TEXT` | yes | — | — | JSON-encoded structured payload |
| `doctrine_version` | `TEXT` | yes | — | — | Stored value |
| `brief_version` | `TEXT` | yes | — | — | Stored value |
| `route` | `TEXT` | no | — | — | Stored value |
| `model` | `TEXT` | no | — | — | Stored value |
| `algorithm_version` | `TEXT` | yes | — | — | Stored value |
| `opened_at` | `TEXT` | yes | — | — | Timestamp (ISO-8601 UTC text) |
| `closed_at` | `TEXT` | no | — | — | Timestamp (ISO-8601 UTC text) |
| `close_reason` | `TEXT` | no | — | — | Stored value |

## Relationships and access paths

No SQLite foreign key is declared. Identifier-looking columns are application-validated soft references where applicable; this is common for YAML-owned entities and cross-generation compatibility seams.

Indexes and uniqueness:

- `idx_lessons_opened` on `opened_at`.
- `sqlite_autoindex_lessons_1` on `id` (unique).

Database triggers:

- `lessons_close_once` — schema-enforced lifecycle or immutability constraint.
- `lessons_no_delete` — schema-enforced lifecycle or immutability constraint.

## Who calls it

### Repository access surface

None found by exact static reference scan.

### Direct SQL readers

- `src/learnloop/attempts/delayed_check_exposure.py`
- `src/learnloop/cli/router.py`
- `src/learnloop/daily_plan/lesson_offer.py`
- `src/learnloop/db/stores/lessons.py`
- `src/learnloop/db/stores/router_suggestions.py`
- `src/learnloop/evsi_calibration/forecast_report.py`
- `src/learnloop/figures/prefetch.py`
- `src/learnloop/recognition/ledger.py`
- `src/learnloop/router_objective/forecast_resolve.py`
- `src/learnloop/router_objective/miss_cause.py`
- `src/learnloop/router_objective/offer_report.py`
- `src/learnloop/router_objective/preference_report.py`
- `src/learnloop/teacher/boundary_debts.py`
- `src/learnloop/teacher/open_lessons.py`
- `src/learnloop/teacher/report.py`
- `src/learnloop/teacher/service.py`
- `src/learnloop/teacher/summaries.py`
- `src/learnloop_sidecar/handlers/notebooks.py`

### Direct SQL writers

- `src/learnloop/db/stores/lessons.py`

### Upstream callers of the repository access surface

None found by exact static reference scan.

> [!note] Static-reference boundary
> These lists are evidence from exact table-name SQL and repository-method calls. Dynamic dispatch and higher-level tests may exercise the table without spelling its name.

## Tests that define behavior

- `tests/check_credit_report_helpers.py`
- `tests/conftest.py`
- `tests/lesson_steps_ls3_helpers.py`
- `tests/lesson_steps_ls4_helpers.py`
- `tests/protection_matrix_helpers.py`
- `tests/te3b_value_helpers.py`
- `tests/teacher_te1_migration_helpers.py`
- `tests/teacher_te2_probes_helpers.py`
- `tests/teacher_te2log_receipt_helpers.py`
- `tests/teacher_te8a_helpers.py`
- `tests/test_ad3_monitoring.py`
- `tests/test_architecture.py`
- `tests/test_check_credit_activation.py`
- `tests/test_check_credit_characterization.py`
- `tests/test_check_credit_report.py`
- `tests/test_check_delivery.py`
- `tests/test_check_view_veil.py`
- `tests/test_difficulty_kinds_apart.py`
- `tests/test_ep2_route_requests.py`
- `tests/test_figures_prefetch_review_fixes.py`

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
CREATE TABLE lessons (
  id TEXT PRIMARY KEY,
  driver TEXT NOT NULL CHECK (driver = 'desktop' OR driver LIKE 'chat:%'),
  origin TEXT NOT NULL CHECK (origin IN ('learner_pick', 'router')),
  origin_ref TEXT,
  entry TEXT NOT NULL CHECK (entry IN ('learning_object', 'reader_selection', 'new_topic')),
  goal_text TEXT NOT NULL,
  goal_json TEXT NOT NULL,
  learning_object_ids_json TEXT NOT NULL,
  doctrine_version TEXT NOT NULL,
  brief_version TEXT NOT NULL,
  route TEXT,
  model TEXT,
  algorithm_version TEXT NOT NULL,
  opened_at TEXT NOT NULL,
  closed_at TEXT,
  close_reason TEXT CHECK (close_reason IS NULL OR close_reason IN (
    'goal_reached', 'learner_stop', 'budget', 'plan_unavailable', 'teacher_contract_failure',
    'protection_changed')),
  CHECK ((closed_at IS NULL) = (close_reason IS NULL))
);
```

## Related notes

- [[Database Catalog#Operations|Sibling tables in this family]]
- [[Table Roles#Raw Ledger|raw_ledger policy]]
- [[Rebuild Ownership]]
- [[State and Persistence]]
- [[Vault Lifecycle]]
