---
title: "sessions"
status: "current"
doc_version: "1.0"
architecture_version: "post-refactor"
last_verified: "2026-09-23"
aliases:
  - "state.sqlite sessions"
  - "table sessions"
table_name: "sessions"
table_role: "workflow"
functionality_status: "active"
domain_family: "scheduling"
introduced_in: "001_initial.sql"
generated: true
source_paths:
  - "src/learnloop/db/table_roles.py"
  - "migrations/001_initial.sql"
  - "src/learnloop/adaptive_difficulty/surprise_forecast.py"
  - "src/learnloop/ai/chatgpt_plan/oauth.py"
  - "src/learnloop/ai/isolation.py"
  - "src/learnloop/capture/report.py"
  - "src/learnloop/cli/hints.py"
  - "src/learnloop/cli/notebook_headless.py"
  - "src/learnloop/companion/hunch.py"
  - "src/learnloop/config/schema.py"
  - "src/learnloop/cli/app.py"
  - "src/learnloop/daily_plan/engine.py"
  - "src/learnloop/daily_plan/reentry.py"
  - "src/learnloop/db/repositories.py"
  - "src/learnloop/db/stores/session_ownership.py"
tags:
  - "learnloop/database/table"
  - "learnloop/database/role/workflow"
  - "learnloop/status/active"
  - "learnloop/domain/scheduling"
---

# `sessions`

> [!info] Active
> The table participates in a current persistence, audit, projection, or workflow contract.

## Why it exists

Tracks learning-session lifecycle state. It lets interrupted or asynchronous work resume without pretending in-flight state is historical evidence. Rows bind `owner_device_id`, `started_at`, `energy`, making the operational relationship explicit. ^table-purpose

It belongs to the **scheduling** navigation family. The family context lives in [[Database Catalog#Scheduling]]. Its persistence behavior follows [[Table Roles#Workflow]].

## Persistence and lifecycle contract

- **Role:** `workflow` — Mutable queue, session, lease, or other in-flight workflow state. It is preserved across rebuilds.
- **Functionality status:** `active`.
- **Introduced by:** `migrations/001_initial.sql`.
- **Schema touched by:** `001_initial.sql`, `029_probe_selection_and_calibration.sql`, `143_instrument_classes.sql`, `161_collection_contract.sql`, `226_session_ownership.sql`.
- **Rebuild owner:** none; this table is preserved by the rebuild umbrella.

For the distinction between SQLite state and human-authored vault files, see [[State and Persistence]]. For whole-vault creation and opening behavior, see [[Vault Lifecycle]]. ^table-lifecycle

## Columns

| Column | SQLite type | Required | Default | Key | Operational reading |
|---|---|---:|---|---|---|
| `id` | `TEXT` | no | — | PRIMARY KEY | Stored value |
| `started_at` | `TEXT` | yes | — | — | Timestamp (ISO-8601 UTC text) |
| `ended_at` | `TEXT` | no | — | — | Timestamp (ISO-8601 UTC text) |
| `energy` | `TEXT` | no | — | — | Stored value |
| `sleep_quality` | `REAL` | no | — | — | Stored value |
| `available_minutes` | `INTEGER` | no | — | — | Stored value |
| `notes_md_path` | `TEXT` | no | — | — | Stored value |
| `updated_at` | `TEXT` | no | — | — | Timestamp (ISO-8601 UTC text) |
| `owner_device_id` | `TEXT` | no | — | — | Application-validated soft reference |
| `owner_generation` | `INTEGER` | yes | `0` | — | Stored value |

## Relationships and access paths

No SQLite foreign key is declared. Identifier-looking columns are application-validated soft references where applicable; this is common for YAML-owned entities and cross-generation compatibility seams.

Indexes and uniqueness:

- `sqlite_autoindex_sessions_1` on `id` (unique).

## Who calls it

### Repository access surface

- `Repository.adopt_session()`
- `Repository.create_session()`
- `Repository.end_open_sessions_except()`
- `Repository.end_session()`
- `Repository.fetch_session()`
- `Repository.find_record()`
- `Repository.latest_session_minutes()`
- `Repository.most_recent_ended_at()`
- `Repository.most_recent_open_session()`
- `Repository.open_session_checkpoints_except()`
- `Repository.review_session_rows()`
- `Repository.session_day_streak()`
- `Repository.session_learner_answers()`
- `Repository.start_session_exclusive()`

### Direct SQL readers

- `src/learnloop/adaptive_difficulty/surprise_forecast.py`
- `src/learnloop/capture/report.py`
- `src/learnloop/companion/hunch.py`
- `src/learnloop/daily_plan/adherence/pause_days.py`
- `src/learnloop/daily_plan/adherence/rings.py`
- `src/learnloop/daily_plan/adherence/wrap_up.py`
- `src/learnloop/daily_plan/objective_inputs.py`
- `src/learnloop/db/repositories.py`
- `src/learnloop/db/stores/practice_state.py`
- `src/learnloop/db/stores/session_ownership.py`
- `src/learnloop/router/outcomes.py`
- `src/learnloop/router_objective/checks.py`
- `src/learnloop/router_objective/decision_state.py`
- `src/learnloop/router_objective/exposure.py`
- `src/learnloop/router_objective/report.py`
- `src/learnloop/router_objective/sessions.py`
- `src/learnloop/router_objective/stop_coin.py`
- `src/learnloop/router_objective/trajectory.py`
- `src/learnloop/teacher/open_lessons.py`
- `src/learnloop_sidecar/handlers/figures.py`
- `src/learnloop_sidecar/handlers/sessions.py`
- `src/learnloop_sidecar/phone_reader.py`

### Direct SQL writers

- `src/learnloop/db/repositories.py`
- `src/learnloop/db/stores/practice_state.py`
- `src/learnloop/db/stores/session_ownership.py`

### Upstream callers of the repository access surface

- `src/learnloop/cli/app.py`
- `src/learnloop/daily_plan/engine.py`
- `src/learnloop/daily_plan/reentry.py`
- `src/learnloop/db/repositories.py`
- `src/learnloop/db/stores/session_ownership.py`
- `src/learnloop/diagnosis/causal_attribution.py`
- `src/learnloop/diagnosis/followups.py`
- `src/learnloop/intent/inline_administration.py`
- `src/learnloop/learner/learner_review_feed.py`
- `src/learnloop/learner/session_learning_diff.py`
- `src/learnloop/reader/workbench.py`
- `src/learnloop/remote/views.py`
- `src/learnloop/scheduling/reentry_summary.py`
- `src/learnloop/scheduling/session_minutes.py`
- `src/learnloop/source_retrieval/deliverable_path.py`
- `src/learnloop_sidecar/context.py`
- `src/learnloop_sidecar/handlers/daily_plan.py`
- `src/learnloop_sidecar/handlers/inspector.py`
- `src/learnloop_sidecar/handlers/practice.py`
- `src/learnloop_sidecar/handlers/reader_tutor.py`

> [!note] Static-reference boundary
> These lists are evidence from exact table-name SQL and repository-method calls. Dynamic dispatch and higher-level tests may exercise the table without spelling its name.

## Tests that define behavior

- `tests/ad23_fakes.py`
- `tests/ad_fakes.py`
- `tests/ad_guard_offer_receipts_helpers.py`
- `tests/conftest.py`
- `tests/ih6_workbench_open_item_helpers.py`
- `tests/plan_determinism_helpers.py`
- `tests/recap_fixtures.py`
- `tests/ro5_calibration_helpers.py`
- `tests/router_r2a_serving_helpers.py`
- `tests/session_ownership_migration_helpers.py`
- `tests/test_ai_tool_isolation.py`
- `tests/test_calibration_sessions.py`
- `tests/test_check_open_door_census.py`
- `tests/test_contrast_pairs.py`
- `tests/test_daily_loop_reentry_break.py`
- `tests/test_daily_loop_reentry_cap.py`
- `tests/test_daily_loop_start_minutes.py`
- `tests/test_daily_plan_owner_decisions.py`
- `tests/test_daily_plan_reentry.py`
- `tests/test_daily_plan_review_regressions.py`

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
CREATE TABLE sessions (
  id TEXT PRIMARY KEY,
  started_at TEXT NOT NULL,
  ended_at TEXT,
  energy TEXT,
  sleep_quality REAL CHECK (sleep_quality IS NULL OR (sleep_quality >= 0.0 AND sleep_quality <= 1.0)),
  available_minutes INTEGER CHECK (available_minutes IS NULL OR available_minutes >= 0),
  notes_md_path TEXT,
  updated_at TEXT
, owner_device_id TEXT, owner_generation INTEGER NOT NULL DEFAULT 0);
```

## Related notes

- [[Database Catalog#Scheduling|Sibling tables in this family]]
- [[Table Roles#Workflow|workflow policy]]
- [[Rebuild Ownership]]
- [[State and Persistence]]
- [[Vault Lifecycle]]
