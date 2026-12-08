---
title: "learning_object_mastery"
status: "current"
doc_version: "1.0"
architecture_version: "post-refactor"
last_verified: "2026-09-23"
aliases:
  - "state.sqlite learning_object_mastery"
  - "table learning_object_mastery"
table_name: "learning_object_mastery"
table_role: "derived"
functionality_status: "active"
domain_family: "learner-state"
introduced_in: "001_initial.sql"
generated: true
source_paths:
  - "src/learnloop/db/table_roles.py"
  - "migrations/001_initial.sql"
  - "src/learnloop/adaptive_difficulty/column_classes.py"
  - "src/learnloop/adaptive_difficulty/protected_tables.py"
  - "src/learnloop/curriculum/knowledge_map_transparency.py"
  - "src/learnloop/curriculum/path_v3.py"
  - "src/learnloop/daily_plan/objective_inputs.py"
  - "src/learnloop/db/repositories.py"
  - "src/learnloop/db/stores/practice_state.py"
  - "src/learnloop/adaptive_difficulty/forecasters.py"
  - "src/learnloop/attempts/attempts.py"
  - "src/learnloop/cli/app.py"
  - "src/learnloop/content/authoring/practice_generation.py"
  - "src/learnloop/content/authoring/rung_variants.py"
  - "src/learnloop/substrate/rebuild_orchestrator.py"
tags:
  - "learnloop/database/table"
  - "learnloop/database/role/derived"
  - "learnloop/status/active"
  - "learnloop/domain/learner-state"
---

# `learning_object_mastery`

> [!info] Active
> The table participates in a current persistence, audit, projection, or workflow contract.

## Why it exists

Materializes the current per-learning-object mastery posterior for learner-facing decisions. Its current rows may be cleared and reconstructed by the registered projection owner. Rows bind `learning_object_id`, `algorithm_version`, `logit_mean`, making the operational relationship explicit. ^table-purpose

It belongs to the **learner state** navigation family. The family context lives in [[Database Catalog#Learner State]]. Its persistence behavior follows [[Table Roles#Derived]].

## Persistence and lifecycle contract

- **Role:** `derived` — Clearable projection reconstructed by exactly one registered replayer.
- **Functionality status:** `active`.
- **Introduced by:** `migrations/001_initial.sql`.
- **Schema touched by:** `001_initial.sql`, `275_writer_fence.sql`.
- **Rebuild owner:** `learning_state`

For the distinction between SQLite state and human-authored vault files, see [[State and Persistence]]. For whole-vault creation and opening behavior, see [[Vault Lifecycle]]. ^table-lifecycle

## Columns

| Column | SQLite type | Required | Default | Key | Operational reading |
|---|---|---:|---|---|---|
| `learning_object_id` | `TEXT` | no | — | PRIMARY KEY | Stored value |
| `logit_mean` | `REAL` | yes | `0.0` | — | Stored value |
| `logit_variance` | `REAL` | yes | `1.0` | — | Stored value |
| `evidence_count` | `INTEGER` | yes | `0` | — | Stored value |
| `last_evidence_at` | `TEXT` | no | — | — | Timestamp (ISO-8601 UTC text) |
| `algorithm_version` | `TEXT` | yes | — | — | Stored value |
| `updated_at` | `TEXT` | yes | — | — | Timestamp (ISO-8601 UTC text) |

## Relationships and access paths

No SQLite foreign key is declared. Identifier-looking columns are application-validated soft references where applicable; this is common for YAML-owned entities and cross-generation compatibility seams.

Indexes and uniqueness:

- `sqlite_autoindex_learning_object_mastery_1` on `learning_object_id` (unique).

Database triggers:

- `writer_fence_learning_object_mastery_insert` — schema-enforced lifecycle or immutability constraint.
- `writer_fence_learning_object_mastery_update` — schema-enforced lifecycle or immutability constraint.

## Who calls it

### Repository access surface

- `Repository._upsert_mastery_state_record()`
- `Repository.find_record()`
- `Repository.mastery_state()`
- `Repository.mastery_states()`
- `Repository.reset_learning_object_derived_state()`
- `Repository.upsert_mastery_state()`

### Direct SQL readers

- `src/learnloop/curriculum/knowledge_map_transparency.py`
- `src/learnloop/curriculum/path_v3.py`
- `src/learnloop/daily_plan/objective_inputs.py`
- `src/learnloop/db/repositories.py`
- `src/learnloop/db/stores/practice_state.py`
- `src/learnloop/router_objective/decision_state.py`
- `src/learnloop/router_objective/tail_serve.py`

### Direct SQL writers

- `src/learnloop/db/repositories.py`
- `src/learnloop/db/stores/practice_state.py`

### Upstream callers of the repository access surface

- `src/learnloop/adaptive_difficulty/forecasters.py`
- `src/learnloop/attempts/attempts.py`
- `src/learnloop/cli/app.py`
- `src/learnloop/content/authoring/practice_generation.py`
- `src/learnloop/content/authoring/rung_variants.py`
- `src/learnloop/content/pipeline/undo_removal.py`
- `src/learnloop/daily_plan/lesson_suggestion.py`
- `src/learnloop/db/repositories.py`
- `src/learnloop/db/stores/attempts.py`
- `src/learnloop/delayed_checks.py`
- `src/learnloop/diagnosis/calibration_sessions.py`
- `src/learnloop/diagnosis/causal_attribution.py`
- `src/learnloop/diagnosis/probe_episodes.py`
- `src/learnloop/diagnosis/probe_hypotheses.py`
- `src/learnloop/diagnosis/probes.py`
- `src/learnloop/goals/exam_session.py`
- `src/learnloop/goals/goal_projection.py`
- `src/learnloop/hints/state.py`
- `src/learnloop/learner/capability_grid.py`
- `src/learnloop/learner/facet_diagnostics.py`

> [!note] Static-reference boundary
> These lists are evidence from exact table-name SQL and repository-method calls. Dynamic dispatch and higher-level tests may exercise the table without spelling its name.

## Tests that define behavior

- `tests/ad23_contract_helpers.py`
- `tests/assumed_known_helpers.py`
- `tests/test_ad2_model.py`
- `tests/test_ad3_reading.py`
- `tests/test_ad3_subject_view.py`
- `tests/test_append_new_coverage_auto_apply.py`
- `tests/test_assumed_known.py`
- `tests/test_demonstrated_needs_certification_not_a_number.py`
- `tests/test_evidence_reading_successor.py`
- `tests/test_facet_outcome_view.py`
- `tests/test_learner_text_gaps.py`
- `tests/test_lesson_weight_facts.py`
- `tests/test_lp_claim_fixes.py`
- `tests/test_lp_claim_fixes_review.py`
- `tests/test_mastery_seed_inputs_migration.py`
- `tests/test_mastery_seed_replay.py`
- `tests/test_migrations.py`
- `tests/test_mvp017_route_check_replay.py`
- `tests/test_one_instant_per_grade.py`
- `tests/test_reader_rd4_carried_and_proposals.py`

Always include `tests/test_migrations.py` and `tests/test_table_roles.py` when changing its schema or role. DERIVED-table changes also require `tests/test_rebuild_orchestrator.py` and `tests/test_shadow_rebuild.py`.

## Extension and modification guidance

1. Put schema evolution in a new numbered file under `migrations/`; never edit the meaning of an already-applied migration for existing vaults.
2. Update `src/learnloop/db/table_roles.py` in the same change. A new table without a role fails the migration-head registry test.
3. Keep SQL access at the repository/store boundary; put policy in the domain callers listed above.
4. Preserve append-only triggers and historical rows. Do not infer that an empty fixture table is safe to drop.
5. Update the single owner in `DERIVED_STATE_REPLAYERS`, then prove same-version rebuild equivalence and shadow isolation.

## Live schema DDL

> [!tip] Why keep the DDL here?
> It captures CHECK constraints and defaults that a column summary can hide. The migration files remain authoritative.

```sql
CREATE TABLE learning_object_mastery (
  learning_object_id TEXT PRIMARY KEY,
  logit_mean REAL NOT NULL DEFAULT 0.0,
  logit_variance REAL NOT NULL DEFAULT 1.0 CHECK (logit_variance >= 0.0),
  evidence_count INTEGER NOT NULL DEFAULT 0 CHECK (evidence_count >= 0),
  last_evidence_at TEXT,
  algorithm_version TEXT NOT NULL,
  updated_at TEXT NOT NULL
);
```

## Related notes

- [[Database Catalog#Learner State|Sibling tables in this family]]
- [[Table Roles#Derived|derived policy]]
- [[Rebuild Ownership]]
- [[State and Persistence]]
- [[Vault Lifecycle]]
