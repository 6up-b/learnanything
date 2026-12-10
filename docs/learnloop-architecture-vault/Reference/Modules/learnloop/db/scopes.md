---
title: "learnloop.db.scopes"
type: "module-reference"
status: "current"
refactor_status: "ACTIVE"
version: "1.0.0"
source_path: "src/learnloop/db/scopes.py"
source_paths:
  - "src/learnloop/db/scopes.py"
generated: true
generated_at: "2026-11-02"
package: "learnloop.db"
layer: "infrastructure"
concepts:
  - "State and Persistence"
  - "Architecture Overview"
workflows:
  - "Inspect Persistent State"
  - "Doctor Migrations and Recovery"
aliases:
  - "learnloop.db.scopes module"
  - "src/learnloop/db/scopes.py"
tags:
  - "docs/module"
  - "architecture/reference"
  - "refactor/active"
  - "layer/infrastructure"
  - "package/learnloop-db"
---

# `learnloop.db.scopes`

> [!info] Generated source reference
> Facts in this note are generated from the Python AST and repository tests, at the commit in [[Reference/_generated|Generated Reference Provenance]]. Purpose and change guidance are conservative inferences from those facts. Regenerate with `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_generate.py`; do not hand-edit generated sections.

Up: [[Reference/Modules/learnloop/db/_package|learnloop.db]] · Root: [[Module Catalog]] · Jump to [[#Public API|API]], [[#Who imports or calls it|callers]], [[#Tests that define behavior|tests]], or [[#Modification guidance|change guidance]].

## Why this module exists

`learnloop.db.scopes` exists within [[Reference/Modules/learnloop/db/_package|learnloop.db]] to own the behavior summarized by its module contract: Connection ownership and nested repository transaction scopes.

The authoritative system-level explanation remains in [[State and Persistence]], [[Architecture Overview]]; this note records where this source module participates rather than restating those concepts.

^module-purpose

## Source facts

| Fact | Value |
|---|---|
| Source | [src/learnloop/db/scopes.py](../../../../../../src/learnloop/db/scopes.py) |
| Source lines | 402 |
| Owning package | [[Reference/Modules/learnloop/db/_package|learnloop.db]] |
| Architecture layer | `infrastructure` |
| Refactor status | `ACTIVE` |

## Public API

- `class JobOwnershipLost(RuntimeError)` ([source](../../../../../../src/learnloop/db/scopes.py), line 17) — An expired or superseded job attempted to publish more state.
- `allow_late_model_records()` ([source](../../../../../../src/learnloop/db/scopes.py), line 69) — Let the model-call store record paid work after its job lost ownership.
- `guard_ingest_writes(path, job_id, worker_id, attempt_count, *, halted=None)` ([source](../../../../../../src/learnloop/db/scopes.py), line 87) — Fence all repositories for this database on the current worker thread (``halted``: a predicate that ends publication too, whatever the lease says).
- `current_ingest_job_id(path) -> str | None` ([source](../../../../../../src/learnloop/db/scopes.py), line 111) — The durable job running on this thread for the database at ``path``, if any.
- `connection_hook(hook)` ([source](../../../../../../src/learnloop/db/scopes.py), line 130) — Pass every connection opened in this context (``connect()``, read-only or writable) to ``hook(connection, path)`` before it is returned.
- `apply_connection_hook(connection, path)` ([source](../../../../../../src/learnloop/db/scopes.py), line 141)
- `guarded_connection(connection, path)` ([source](../../../../../../src/learnloop/db/scopes.py), line 148)
- `class OwnedConnection` ([source](../../../../../../src/learnloop/db/scopes.py), line 243) — Close a borrowed repository connection at the end of its with block.
  - `__init__(self, connection: sqlite3.Connection)` (line 250; internal)
  - `__getattr__(self, name: str) -> Any` (line 253; internal)
  - `__setattr__(self, name: str, value: Any) -> None` (line 256; internal)
  - `__enter__(self)` (line 259; internal)
  - `__exit__(self, *exc)` (line 262; internal)
- `class AtomicConnection` ([source](../../../../../../src/learnloop/db/scopes.py), line 269) — Keep store methods' own commits inside an owning transaction.
  - `__init__(self, connection: sqlite3.Connection)` (line 278; internal)
  - `__getattr__(self, name: str) -> Any` (line 284; internal)
  - `isolation_level(self)` (line 288; public)
  - `isolation_level(self, value)` (line 292; public)
  - `_savepoint(self) -> str` (line 296; internal)
  - `__enter__(self)` (line 302; internal)
  - `__exit__(self, exc_type, exc, traceback)` (line 306; internal)
  - `execute(self, sql, parameters=())` (line 314; public)
  - `executescript(self, _script)` (line 327; public)
  - `cursor(self, *args, **kwargs)` (line 330; public)
  - `commit(self)` (line 333; public)
  - `rollback(self)` (line 338; public)
  - `close(self)` (line 348; public)
- `pinned_repository_call(function)` ([source](../../../../../../src/learnloop/db/scopes.py), line 373) — Reuse a connection for short local work, preserving each write commit.
- `atomic_repository_call(function)` ([source](../../../../../../src/learnloop/db/scopes.py), line 386) — Wrap a local operation with a named repository argument atomically.

### Module constants

- `_LEADING_COMMENTS` ([src/learnloop/db/scopes.py](../../../../../../src/learnloop/db/scopes.py), line 41)
- `_WRITE_VERBS` ([src/learnloop/db/scopes.py](../../../../../../src/learnloop/db/scopes.py), line 42)
- `_STRING_LITERALS` ([src/learnloop/db/scopes.py](../../../../../../src/learnloop/db/scopes.py), line 43)
- `_CTE_WRITE` ([src/learnloop/db/scopes.py](../../../../../../src/learnloop/db/scopes.py), line 48)

## Internal implementation anchors

- `class _JobGuard` ([source](../../../../../../src/learnloop/db/scopes.py), line 22)
- `_is_write_statement(sql: str) -> bool` ([source](../../../../../../src/learnloop/db/scopes.py), line 54) — Whether a statement can modify the database.
- `class _GuardedConnection` ([source](../../../../../../src/learnloop/db/scopes.py), line 156)
- `class _GuardedCursor` ([source](../../../../../../src/learnloop/db/scopes.py), line 224)
- `class _AtomicCursor` ([source](../../../../../../src/learnloop/db/scopes.py), line 352) — Cursor transaction statements must obey the same borrowing rules.

## Who imports or calls it

> [!note] Static evidence boundary
> “Calls” below means a direct call through a statically imported name that the AST can resolve. Registry, entry-point, reflection, and string-based dispatch can add runtime consumers.

- [[Reference/Modules/learnloop/adaptive_difficulty/generation|learnloop.adaptive_difficulty.generation]] — imports `current_ingest_job_id`; statically calls `current_ingest_job_id`
- [[Reference/Modules/learnloop/adaptive_difficulty/operation|learnloop.adaptive_difficulty.operation]] — imports `connection_hook`; statically calls `connection_hook`
- [[Reference/Modules/learnloop/attempts/evidence_capture|learnloop.attempts.evidence_capture]] — imports `OwnedConnection`
- [[Reference/Modules/learnloop/content/pipeline/add_source|learnloop.content.pipeline.add_source]] — imports `JobOwnershipLost`
- [[Reference/Modules/learnloop/content/pipeline/runner|learnloop.content.pipeline.runner]] — imports `JobOwnershipLost`, `guard_ingest_writes`; statically calls `JobOwnershipLost`, `guard_ingest_writes`
- [[Reference/Modules/learnloop/db/connection|learnloop.db.connection]] — imports `apply_connection_hook`, `current_ingest_job_id`, `guarded_connection`; statically calls `apply_connection_hook`, `current_ingest_job_id`, `guarded_connection`
- [[Reference/Modules/learnloop/db/repositories|learnloop.db.repositories]] — imports `AtomicConnection`, `OwnedConnection`; statically calls `AtomicConnection`, `OwnedConnection`
- [[Reference/Modules/learnloop/db/stores/model_calls|learnloop.db.stores.model_calls]] — imports `allow_late_model_records`; statically calls `allow_late_model_records`
- [[Reference/Modules/learnloop/learner/capability_grid|learnloop.learner.capability_grid]] — imports `pinned_repository_call`
- [[Reference/Modules/learnloop/learner/facet_diagnostics|learnloop.learner.facet_diagnostics]] — imports `pinned_repository_call`
- [[Reference/Modules/learnloop/learner/facet_evidence_timeline|learnloop.learner.facet_evidence_timeline]] — imports `pinned_repository_call`
- [[Reference/Modules/learnloop/learner/learner_review_feed|learnloop.learner.learner_review_feed]] — imports `pinned_repository_call`
- [[Reference/Modules/learnloop/learner/recall_coverage|learnloop.learner.recall_coverage]] — imports `pinned_repository_call`
- [[Reference/Modules/learnloop/scheduling/scheduler|learnloop.scheduling.scheduler]] — imports `pinned_repository_call`
- [[Reference/Modules/learnloop/substrate/family_memory|learnloop.substrate.family_memory]] — imports `atomic_repository_call`
- [[Reference/Modules/learnloop/substrate/rebuild_orchestrator|learnloop.substrate.rebuild_orchestrator]] — imports `atomic_repository_call`
- [[Reference/Modules/learnloop_sidecar/handlers/serializers|learnloop_sidecar.handlers.serializers]] — imports `pinned_repository_call`

## Dependencies

### LearnLoop dependencies

- [[Reference/Modules/learnloop/db/connection|learnloop.db.connection]] — imports `connect`; calls `connect`
- [[Reference/Modules/learnloop/db/stores/ingest_queue|learnloop.db.stores.ingest_queue]] — imports `JobOwner`, `owns_ingest_job`; calls `JobOwner`, `owns_ingest_job`
- [[Reference/Modules/learnloop/vault_lock|learnloop.vault_lock]] — imports `guard_vault_mutations`; calls `guard_vault_mutations`

### Platform and third-party dependencies

- Standard library: `__future__`, `contextlib`, `contextvars`, `dataclasses`, `functools`, `inspect`, `pathlib`, `re`, `sqlite3`, `typing`
- Third party: none imported directly

## Larger workflow participation

Use this module in context through:

- [[Inspect Persistent State]]
- [[Doctor Migrations and Recovery]]

Static participation evidence comes from [[Reference/Modules/learnloop/adaptive_difficulty/generation|learnloop.adaptive_difficulty.generation]], [[Reference/Modules/learnloop/adaptive_difficulty/operation|learnloop.adaptive_difficulty.operation]], [[Reference/Modules/learnloop/attempts/evidence_capture|learnloop.attempts.evidence_capture]], [[Reference/Modules/learnloop/content/pipeline/add_source|learnloop.content.pipeline.add_source]], [[Reference/Modules/learnloop/content/pipeline/runner|learnloop.content.pipeline.runner]] and 12 more.

The workflow notes own end-to-end sequencing; this reference owns only the module-level source map, contracts, and change surface.

## Tests that define behavior

- [tests/connection_reuse.py](../../../../../../tests/connection_reuse.py) — direct import
- [tests/test_ingest_ownership.py](../../../../../../tests/test_ingest_ownership.py) — direct import
  - `test_a_cte_read_is_not_fenced_but_a_cte_write_is`
  - `test_a_replaced_attempt_still_saves_its_paid_checkpoint`
  - `test_a_replaced_ingest_cannot_create_a_subject`
  - `test_a_replaced_ingest_cannot_publish_its_source_note_or_goal_linkage`
  - `test_late_usage_is_retained_after_takeover_without_restoring_publication_authority`
  - `test_stale_worker_cannot_finish_or_publish_after_replacement`
- [tests/test_lesson_steps_ls4_faults.py](../../../../../../tests/test_lesson_steps_ls4_faults.py) — direct import
- [tests/test_openai_chat_client.py](../../../../../../tests/test_openai_chat_client.py) — direct import
  - `test_observer_control_exceptions_propagate_unchanged`
- [tests/test_rebuild_orchestrator.py](../../../../../../tests/test_rebuild_orchestrator.py) — direct import
  - `test_content_recalibration_replay_cannot_lose_its_ingest_lease_midway`
- [tests/test_secondary_attach.py](../../../../../../tests/test_secondary_attach.py) — direct import
- [tests/test_sidecar_stops_serving.py](../../../../../../tests/test_sidecar_stops_serving.py) — direct import
  - `test_an_ingest_job_in_flight_at_the_refusal_writes_nothing_after_it`

## Modification guidance

- Change persistence mechanics or the owning table-family API here. Schema changes must include a migration, an explicit table role, and rebuild/compatibility review.
- Run the directly importing tests below, then the architecture/import-linter checks when imports or public ownership change.

### Regeneration and review checklist

1. Modify [src/learnloop/db/scopes.py](../../../../../../src/learnloop/db/scopes.py) and its owning tests.
2. Regenerate [[Module Catalog]] so imports, symbols, source provenance, and test anchors remain current.
3. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_validate.py`.
4. If ownership or workflow behavior changed, update the linked canonical concept or workflow note—not a duplicate explanation here.
