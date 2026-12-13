---
title: "learnloop_sidecar.context"
type: "module-reference"
status: "current"
refactor_status: "ACTIVE"
version: "1.0.0"
source_path: "src/learnloop_sidecar/context.py"
source_paths:
  - "src/learnloop_sidecar/context.py"
generated: true
generated_at: "2026-11-02"
package: "learnloop_sidecar"
layer: "adapter"
concepts:
  - "Architecture Overview"
workflows:
  - "Initialize a Vault"
  - "Start a Learning Cycle"
  - "Import Canonical Sources"
  - "Process Model Output"
  - "Inspect Persistent State"
aliases:
  - "learnloop_sidecar.context module"
  - "src/learnloop_sidecar/context.py"
tags:
  - "docs/module"
  - "architecture/reference"
  - "refactor/active"
  - "layer/adapter"
  - "package/learnloop-sidecar"
---

# `learnloop_sidecar.context`

> [!info] Generated source reference
> Facts in this note are generated from the Python AST and repository tests, at the commit in [[Reference/_generated|Generated Reference Provenance]]. Purpose and change guidance are conservative inferences from those facts. Regenerate with `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_generate.py`; do not hand-edit generated sections.

Up: [[Reference/Modules/learnloop_sidecar/_package|learnloop_sidecar]] · Root: [[Module Catalog]] · Jump to [[#Public API|API]], [[#Who imports or calls it|callers]], [[#Tests that define behavior|tests]], or [[#Modification guidance|change guidance]].

## Why this module exists

This module keeps context behavior inside its owning package, [[Reference/Modules/learnloop_sidecar/_package|learnloop_sidecar]]. Its public surface centers on `unservable_error`, `LoadedVaultProvider`, `SidecarContext`, `subjects_practised_first`, `vault_summary`, `config_dto`, `available_grading_providers`, `runtime_health` and 4 more public symbols.

The authoritative system-level explanation remains in [[Architecture Overview]]; this note records where this source module participates rather than restating those concepts.

^module-purpose

## Source facts

| Fact | Value |
|---|---|
| Source | [src/learnloop_sidecar/context.py](../../../../../src/learnloop_sidecar/context.py) |
| Source lines | 1631 |
| Owning package | [[Reference/Modules/learnloop_sidecar/_package|learnloop_sidecar]] |
| Architecture layer | `adapter` |
| Refactor status | `ACTIVE` |

## Public API

- `unservable_error(refused: Unservable) -> SidecarError` ([source](../../../../../src/learnloop_sidecar/context.py), line 71) — The desktop's error for an unservable vault: its message names what to run.
- `class LoadedVaultProvider` ([source](../../../../../src/learnloop_sidecar/context.py), line 88) — A context's loaded vault (called) and its reload generation.
  - `__init__(self, context: 'SidecarContext') -> None` (line 91; internal)
  - `__call__(self) -> LoadedVault | None` (line 94; internal)
  - `generation(self) -> int` (line 97; public)
  - `snapshot(self) -> tuple[LoadedVault | None, int]` (line 100; public) — ``(vault, generation)``, read together under the publication lock.
  - `admit(self, generation: Any) -> bool` (line 106; public) — Whether the snapshot ``generation`` is still the published one.
- `class SidecarContext` ([source](../../../../../src/learnloop_sidecar/context.py), line 120)
  - `origin_device_id(self) -> str | None` (line 197; public) — The device a session-scoped request comes from; None is the desktop.
  - `acting_as(self, origin: RequestOrigin | None) -> Iterator[None]` (line 203; public) — The one way a host sets the origin: around one call, restored after it.
  - `__setattr__(self, name: str, value: Any) -> None` (line 215; internal)
  - `load(self, vault_path: str | Path, *, maintenance: bool=True) -> None` (line 231; public)
  - `load_secondary(self, vault_path: str | Path, *, bind_ingest: bool=False) -> None` (line 391; public) — Attach to a vault another process is primary for, writing nothing while attaching.
  - `refresh_if_content_changed(self, *, now: float | None=None) -> bool` (line 475; public) — Reload a secondary context when another process changed the vault's files.
  - `reconcile_hint_work(self) -> None` (line 504; public) — At a vault's open, queue the replies to hints and discriminating answers whose learner-text job never committed, and start, in the background, the outcome placements of hinted attempts that never got one (a process that ended before scheduling, or a placement a vault switch fenc…
  - `prepare_new_revisions(self, previous: LoadedVault | None, item_ids: list[str] | None=None) -> None` (line 548; public) — The item feature audit and ``llm_v1:item`` of item revisions published, imported or edited since the last load (or the watcher's changed items), in the background on the vault's build registry.
  - `loaded_vault(self) -> 'LoadedVaultProvider'` (line 579; public) — The provider of the vault loaded now: a background job checks its requests against this vault's held-out predicate at each check, not the one it was started with, so a same-vault reload's source-set or exam-scope edit is seen; its ``generation()`` is :attr:`vault_generation`.
  - `close_background_builds(self) -> bool` (line 587; public) — Drain the approach-map builds (shutdown and EOF; bounded, never hangs).
  - `close(self) -> None` (line 592; public) — Stop every background thread this context owns (the ``shutdown`` RPC, EOF, and whoever else ends a context: a test's teardown, a host that drops it).
  - `_stop_notebooks(self, vault_key: str | None, *, closing: bool=False) -> None` (line 625; internal) — Stop the notebook sessions of every vault but ``vault_key`` (all of them, and the runtime's thread, when the context closes).
  - `_stop_carried_valuations(self) -> None` (line 637; internal) — The router's deferred carried valuations of this vault (``objective_job.stop_carries``): stopped, taken off the registry and joined for a bounded time.
  - `_prefetch_gaps(self) -> None` (line 653; internal)
  - `_settle_pad_text(self) -> None` (line 661; internal)
  - `_worker_target(self) -> tuple[LoadedVault, Path] | None` (line 676; internal)
  - `recover_import_key_checks(self) -> None` (line 681; public) — Resume the key checks of imported exercises a dead process left incomplete.
  - `settle_followup_workflows_when_off(self) -> None` (line 725; public)
  - `resume_post_attempt_jobs(self) -> None` (line 737; public) — Wake the worker when the durable queue holds unfinished jobs.
  - `_resume_probe_router(self) -> None` (line 758; internal) — The probe router's decisions a previous process left waiting: its learner-lane status reads answered ``pending``, or a router-owned episode waits on its next observation, and the job had not decided yet.
  - `reload(self, *, maintenance: bool=True) -> None` (line 778; public)
  - `refresh_vault_files(self, relative_paths: list[str], *, expected_root: str | Path | None=None) -> dict[str, Any]` (line 788; public) — Incrementally refresh watcher-reported Practice Item files.
  - `_full_refresh(self, *, practice: bool=False) -> dict[str, Any]` (line 943; internal)
  - `require_vault(self) -> tuple[LoadedVault, Repository]` (line 955; public) — The bound vault and its repository, for a handler; refused while the vault is unservable.
  - `serving(self) -> bool` (line 964; public) — Whether the bound vault may be served: no refusal holds, and no activation journal stands beside its database (one ``stat``).
  - `_stop_serving(self, refused: Unservable) -> None` (line 979; internal)
  - `_stop_bound_runners(self) -> None` (line 988; internal) — The runners bound with the repository at load, stopped at the refusal: they never ask ``serving()`` themselves.
  - `_stops_serving_when_refused(self, target: Path) -> Iterator[None]` (line 1001; internal) — Around a load: a refusal of the vault already bound here stops serving it (the cached vault is the one refused); the refusal propagates either way.
  - `app_snapshot(self) -> dict[str, Any]` (line 1013; public)
- `subjects_practised_first(vault: LoadedVault) -> list[str]` ([source](../../../../../src/learnloop_sidecar/context.py), line 1114) — Subject ids, the ones the learner practises most first, then by name.
- `vault_summary(vault: LoadedVault) -> dict[str, Any]` ([source](../../../../../src/learnloop_sidecar/context.py), line 1137)
- `config_dto(vault: LoadedVault) -> dict[str, Any]` ([source](../../../../../src/learnloop_sidecar/context.py), line 1198)
- `available_grading_providers(vault: LoadedVault) -> list[str]` ([source](../../../../../src/learnloop_sidecar/context.py), line 1328) — Selectable grading backends: configured AI providers, manual.
- `runtime_health(vault: LoadedVault, repository: Repository, grading_override: str | None=None) -> dict[str, Any]` ([source](../../../../../src/learnloop_sidecar/context.py), line 1348)
- `session_snapshot(repository: Repository, session_id: str) -> dict[str, Any] | None` ([source](../../../../../src/learnloop_sidecar/context.py), line 1481)
- `checkpoint_dto(row: dict[str, Any]) -> dict[str, Any]` ([source](../../../../../src/learnloop_sidecar/context.py), line 1512)
- `teach_back_envelope(current_answer: Any) -> dict[str, Any] | None` ([source](../../../../../src/learnloop_sidecar/context.py), line 1589) — Parse a teach-back conversation envelope from checkpoint current_answer.
- `mastery_dto(repository: Repository, learning_object_id: str, vault: LoadedVault | None=None) -> dict[str, Any] | None` ([source](../../../../../src/learnloop_sidecar/context.py), line 1613)

### Module constants

- `_LOGGER` ([src/learnloop_sidecar/context.py](../../../../../src/learnloop_sidecar/context.py), line 60)
- `UNSERVABLE` ([src/learnloop_sidecar/context.py](../../../../../src/learnloop_sidecar/context.py), line 67)

## Internal implementation anchors

- `_forget_reading_choice() -> None` ([source](../../../../../src/learnloop_sidecar/context.py), line 1030) — Drop the plan's memoized reading choice and close its database watcher when a context loads, attaches, switches or closes, so a database restored at the same path is never watched through the old file.
- `_complete_interrupted_activation(vault_root: Path) -> None` ([source](../../../../../src/learnloop_sidecar/context.py), line 1040) — Complete an activation a dead upgrade left journalled.
- `_recover_facet_identity_actions(vault_root: Path, repository: Repository) -> bool` ([source](../../../../../src/learnloop_sidecar/context.py), line 1055) — Finish interrupted facet merges/undos; True when the vault files may have changed.
- `_recover_apply_intents(vault_root: Path, repository: Repository) -> bool` ([source](../../../../../src/learnloop_sidecar/context.py), line 1077) — Finish proposal applies left mid-flight; True when the vault files may have changed.
- `_adopt_reference_questions(vault: LoadedVault, repository: Repository) -> bool` ([source](../../../../../src/learnloop_sidecar/context.py), line 1104) — Run the reader's reference-question adoption sweep; never block a load.
- `_adaptive_difficulty_dto(config: Any) -> dict[str, Any]` ([source](../../../../../src/learnloop_sidecar/context.py), line 1163)
- `_figures_help(vault: LoadedVault) -> bool` ([source](../../../../../src/learnloop_sidecar/context.py), line 1172)
- `_lessons_active(vault: LoadedVault) -> bool` ([source](../../../../../src/learnloop_sidecar/context.py), line 1178)
- `_teacher_dto(vault: LoadedVault) -> dict[str, Any]` ([source](../../../../../src/learnloop_sidecar/context.py), line 1184) — ``lessons`` while lessons may open; ``suggestions`` while Today may suggest one; ``te2`` (lessons may open on a typed goal and Today offers "Continue your lesson") with ``lessons``, which the desktop still reads (absent otherwise).
- `_settings_ready(vault: LoadedVault) -> bool` ([source](../../../../../src/learnloop_sidecar/context.py), line 1381) — Whether every distinct provider the app routes to is configured/ready.
- `_ai_health(vault: LoadedVault, grading_override: str | None) -> dict[str, Any]` ([source](../../../../../src/learnloop_sidecar/context.py), line 1431) — The health.ai dto, honoring the runtime grading override.

## Who imports or calls it

> [!note] Static evidence boundary
> “Calls” below means a direct call through a statically imported name that the AST can resolve. Registry, entry-point, reflection, and string-based dispatch can add runtime consumers.

- [[Reference/Modules/learnloop_sidecar/handlers/adaptive_difficulty|learnloop_sidecar.handlers.adaptive_difficulty]] — imports `SidecarContext`
- [[Reference/Modules/learnloop_sidecar/handlers/adherence|learnloop_sidecar.handlers.adherence]] — imports `SidecarContext`
- [[Reference/Modules/learnloop_sidecar/handlers/adjudication|learnloop_sidecar.handlers.adjudication]] — imports `SidecarContext`
- [[Reference/Modules/learnloop_sidecar/handlers/ai_providers|learnloop_sidecar.handlers.ai_providers]] — imports `SidecarContext`, `available_grading_providers`; statically calls `available_grading_providers`
- [[Reference/Modules/learnloop_sidecar/handlers/animation|learnloop_sidecar.handlers.animation]] — imports `SidecarContext`
- [[Reference/Modules/learnloop_sidecar/handlers/app|learnloop_sidecar.handlers.app]] — imports `SidecarContext`, `config_dto`, `runtime_health`, `vault_summary`; statically calls `config_dto`, `runtime_health`, `vault_summary`
- [[Reference/Modules/learnloop_sidecar/handlers/as_printed|learnloop_sidecar.handlers.as_printed]] — imports `SidecarContext`
- [[Reference/Modules/learnloop_sidecar/handlers/calibration|learnloop_sidecar.handlers.calibration]] — imports `SidecarContext`
- [[Reference/Modules/learnloop_sidecar/handlers/capture|learnloop_sidecar.handlers.capture]] — imports `SidecarContext`
- [[Reference/Modules/learnloop_sidecar/handlers/chatgpt_plan|learnloop_sidecar.handlers.chatgpt_plan]] — imports `SidecarContext`
- [[Reference/Modules/learnloop_sidecar/handlers/claims|learnloop_sidecar.handlers.claims]] — imports `SidecarContext`
- [[Reference/Modules/learnloop_sidecar/handlers/cli|learnloop_sidecar.handlers.cli]] — imports `SidecarContext`
- [[Reference/Modules/learnloop_sidecar/handlers/companion|learnloop_sidecar.handlers.companion]] — imports `SidecarContext`
- [[Reference/Modules/learnloop_sidecar/handlers/companion_ask|learnloop_sidecar.handlers.companion_ask]] — imports `SidecarContext`
- [[Reference/Modules/learnloop_sidecar/handlers/compare_scope|learnloop_sidecar.handlers.compare_scope]] — imports `SidecarContext`
- [[Reference/Modules/learnloop_sidecar/handlers/correspondents|learnloop_sidecar.handlers.correspondents]] — imports `SidecarContext`
- [[Reference/Modules/learnloop_sidecar/handlers/daily_plan|learnloop_sidecar.handlers.daily_plan]] — imports `SidecarContext`
- [[Reference/Modules/learnloop_sidecar/handlers/deliverables|learnloop_sidecar.handlers.deliverables]] — imports `SidecarContext`
- [[Reference/Modules/learnloop_sidecar/handlers/desks|learnloop_sidecar.handlers.desks]] — imports `SidecarContext`
- [[Reference/Modules/learnloop_sidecar/handlers/diagnosis_card|learnloop_sidecar.handlers.diagnosis_card]] — imports `SidecarContext`
- [[Reference/Modules/learnloop_sidecar/handlers/exams|learnloop_sidecar.handlers.exams]] — imports `SidecarContext`
- [[Reference/Modules/learnloop_sidecar/handlers/facet_detail|learnloop_sidecar.handlers.facet_detail]] — imports `SidecarContext`
- [[Reference/Modules/learnloop_sidecar/handlers/facet_identity|learnloop_sidecar.handlers.facet_identity]] — imports `SidecarContext`
- [[Reference/Modules/learnloop_sidecar/handlers/facets|learnloop_sidecar.handlers.facets]] — imports `SidecarContext`
- [[Reference/Modules/learnloop_sidecar/handlers/feedback|learnloop_sidecar.handlers.feedback]] — imports `SidecarContext`
- [[Reference/Modules/learnloop_sidecar/handlers/figures|learnloop_sidecar.handlers.figures]] — imports `SidecarContext`
- [[Reference/Modules/learnloop_sidecar/handlers/first_run|learnloop_sidecar.handlers.first_run]] — imports `SidecarContext`
- [[Reference/Modules/learnloop_sidecar/handlers/followup|learnloop_sidecar.handlers.followup]] — imports `SidecarContext`
- [[Reference/Modules/learnloop_sidecar/handlers/goal_lens|learnloop_sidecar.handlers.goal_lens]] — imports `SidecarContext`
- [[Reference/Modules/learnloop_sidecar/handlers/goals|learnloop_sidecar.handlers.goals]] — imports `SidecarContext`
- [[Reference/Modules/learnloop_sidecar/handlers/graph|learnloop_sidecar.handlers.graph]] — imports `SidecarContext`
- [[Reference/Modules/learnloop_sidecar/handlers/graph_edit|learnloop_sidecar.handlers.graph_edit]] — imports `SidecarContext`
- [[Reference/Modules/learnloop_sidecar/handlers/hints|learnloop_sidecar.handlers.hints]] — imports `SidecarContext`
- [[Reference/Modules/learnloop_sidecar/handlers/ingest|learnloop_sidecar.handlers.ingest]] — imports `SidecarContext`
- [[Reference/Modules/learnloop_sidecar/handlers/ink|learnloop_sidecar.handlers.ink]] — imports `SidecarContext`
- [[Reference/Modules/learnloop_sidecar/handlers/inline_checks|learnloop_sidecar.handlers.inline_checks]] — imports `SidecarContext`, `session_snapshot`; statically calls `session_snapshot`
- [[Reference/Modules/learnloop_sidecar/handlers/inspector|learnloop_sidecar.handlers.inspector]] — imports `SidecarContext`
- [[Reference/Modules/learnloop_sidecar/handlers/intent|learnloop_sidecar.handlers.intent]] — imports `SidecarContext`
- [[Reference/Modules/learnloop_sidecar/handlers/item_authoring|learnloop_sidecar.handlers.item_authoring]] — imports `SidecarContext`
- [[Reference/Modules/learnloop_sidecar/handlers/kept_comparisons|learnloop_sidecar.handlers.kept_comparisons]] — imports `SidecarContext`
- [[Reference/Modules/learnloop_sidecar/handlers/knowledge_map|learnloop_sidecar.handlers.knowledge_map]] — imports `SidecarContext`
- [[Reference/Modules/learnloop_sidecar/handlers/knowledge_map_v3|learnloop_sidecar.handlers.knowledge_map_v3]] — imports `SidecarContext`
- [[Reference/Modules/learnloop_sidecar/handlers/knowledge_model|learnloop_sidecar.handlers.knowledge_model]] — imports `SidecarContext`
- [[Reference/Modules/learnloop_sidecar/handlers/learner_gaps|learnloop_sidecar.handlers.learner_gaps]] — imports `SidecarContext`
- [[Reference/Modules/learnloop_sidecar/handlers/lesson|learnloop_sidecar.handlers.lesson]] — imports `SidecarContext`
- [[Reference/Modules/learnloop_sidecar/handlers/library|learnloop_sidecar.handlers.library]] — imports `SidecarContext`
- [[Reference/Modules/learnloop_sidecar/handlers/library_ask|learnloop_sidecar.handlers.library_ask]] — imports `SidecarContext`
- [[Reference/Modules/learnloop_sidecar/handlers/library_exercises|learnloop_sidecar.handlers.library_exercises]] — imports `SidecarContext`
- [[Reference/Modules/learnloop_sidecar/handlers/measurement|learnloop_sidecar.handlers.measurement]] — imports `SidecarContext`
- [[Reference/Modules/learnloop_sidecar/handlers/notebooks|learnloop_sidecar.handlers.notebooks]] — imports `SidecarContext`
- [[Reference/Modules/learnloop_sidecar/handlers/notes|learnloop_sidecar.handlers.notes]] — imports `SidecarContext`
- [[Reference/Modules/learnloop_sidecar/handlers/pads|learnloop_sidecar.handlers.pads]] — imports `SidecarContext`, `teach_back_envelope`; statically calls `teach_back_envelope`
- [[Reference/Modules/learnloop_sidecar/handlers/pads_v3|learnloop_sidecar.handlers.pads_v3]] — imports `SidecarContext`
- [[Reference/Modules/learnloop_sidecar/handlers/passage_union|learnloop_sidecar.handlers.passage_union]] — imports `SidecarContext`
- [[Reference/Modules/learnloop_sidecar/handlers/path_v3|learnloop_sidecar.handlers.path_v3]] — imports `SidecarContext`
- [[Reference/Modules/learnloop_sidecar/handlers/placement|learnloop_sidecar.handlers.placement]] — imports `SidecarContext`
- [[Reference/Modules/learnloop_sidecar/handlers/practice|learnloop_sidecar.handlers.practice]] — imports `SidecarContext`
- [[Reference/Modules/learnloop_sidecar/handlers/practice_index|learnloop_sidecar.handlers.practice_index]] — imports `SidecarContext`
- [[Reference/Modules/learnloop_sidecar/handlers/proposals|learnloop_sidecar.handlers.proposals]] — imports `SidecarContext`
- [[Reference/Modules/learnloop_sidecar/handlers/provenance|learnloop_sidecar.handlers.provenance]] — imports `SidecarContext`
- [[Reference/Modules/learnloop_sidecar/handlers/queue|learnloop_sidecar.handlers.queue]] — imports `SidecarContext`
- [[Reference/Modules/learnloop_sidecar/handlers/reader|learnloop_sidecar.handlers.reader]] — imports `SidecarContext`
- [[Reference/Modules/learnloop_sidecar/handlers/reader_cue_discovery|learnloop_sidecar.handlers.reader_cue_discovery]] — imports `SidecarContext`
- [[Reference/Modules/learnloop_sidecar/handlers/reader_followups|learnloop_sidecar.handlers.reader_followups]] — imports `SidecarContext`
- [[Reference/Modules/learnloop_sidecar/handlers/reader_intent|learnloop_sidecar.handlers.reader_intent]] — imports `SidecarContext`
- [[Reference/Modules/learnloop_sidecar/handlers/reading_paths|learnloop_sidecar.handlers.reading_paths]] — imports `SidecarContext`
- [[Reference/Modules/learnloop_sidecar/handlers/recap|learnloop_sidecar.handlers.recap]] — imports `SidecarContext`
- [[Reference/Modules/learnloop_sidecar/handlers/registry|learnloop_sidecar.handlers.registry]] — imports `SidecarContext`
- [[Reference/Modules/learnloop_sidecar/handlers/remediation|learnloop_sidecar.handlers.remediation]] — imports `SidecarContext`
- [[Reference/Modules/learnloop_sidecar/handlers/review|learnloop_sidecar.handlers.review]] — imports `SidecarContext`
- [[Reference/Modules/learnloop_sidecar/handlers/router_objective|learnloop_sidecar.handlers.router_objective]] — imports `SidecarContext`
- [[Reference/Modules/learnloop_sidecar/handlers/search|learnloop_sidecar.handlers.search]] — imports `SidecarContext`
- [[Reference/Modules/learnloop_sidecar/handlers/serializers|learnloop_sidecar.handlers.serializers]] — imports `mastery_dto`; statically calls `mastery_dto`
- [[Reference/Modules/learnloop_sidecar/handlers/sessions|learnloop_sidecar.handlers.sessions]] — imports `SidecarContext`, `session_snapshot`; statically calls `session_snapshot`
- [[Reference/Modules/learnloop_sidecar/handlers/settings|learnloop_sidecar.handlers.settings]] — imports `SidecarContext`, `runtime_health`; statically calls `runtime_health`
- [[Reference/Modules/learnloop_sidecar/handlers/side_by_side|learnloop_sidecar.handlers.side_by_side]] — imports `SidecarContext`
- [[Reference/Modules/learnloop_sidecar/handlers/source_flow|learnloop_sidecar.handlers.source_flow]] — imports `SidecarContext`
- [[Reference/Modules/learnloop_sidecar/handlers/source_service|learnloop_sidecar.handlers.source_service]] — imports `SidecarContext`
- [[Reference/Modules/learnloop_sidecar/handlers/sqlite_admin|learnloop_sidecar.handlers.sqlite_admin]] — imports `SidecarContext`
- [[Reference/Modules/learnloop_sidecar/handlers/teach_back|learnloop_sidecar.handlers.teach_back]] — imports `SidecarContext`, `teach_back_envelope`; statically calls `teach_back_envelope`
- [[Reference/Modules/learnloop_sidecar/handlers/tutor_qa|learnloop_sidecar.handlers.tutor_qa]] — imports `SidecarContext`
- [[Reference/Modules/learnloop_sidecar/handlers/vault|learnloop_sidecar.handlers.vault]] — imports `SidecarContext`
- [[Reference/Modules/learnloop_sidecar/handlers/video|learnloop_sidecar.handlers.video]] — imports `SidecarContext`
- [[Reference/Modules/learnloop_sidecar/handlers/why|learnloop_sidecar.handlers.why]] — imports `SidecarContext`
- [[Reference/Modules/learnloop_sidecar/handlers/workbench|learnloop_sidecar.handlers.workbench]] — imports `SidecarContext`, `session_snapshot`; statically calls `session_snapshot`
- [[Reference/Modules/learnloop_sidecar/handlers/workbench_help|learnloop_sidecar.handlers.workbench_help]] — imports `SidecarContext`
- [[Reference/Modules/learnloop_sidecar/handlers/workbench_rw2c|learnloop_sidecar.handlers.workbench_rw2c]] — imports `SidecarContext`
- [[Reference/Modules/learnloop_sidecar/server|learnloop_sidecar.server]] — imports `SidecarContext`, `UNSERVABLE`, `unservable_error`; statically calls `SidecarContext`, `unservable_error`

## Dependencies

### LearnLoop dependencies

- [[Reference/Modules/learnloop/activation_journal|learnloop.activation_journal]] — imports `module`; calls `InterruptedActivation`, `completing`, `install_completer`, `message`, `pending`
- [[Reference/Modules/learnloop/adaptive_difficulty/background|learnloop.adaptive_difficulty.background]] — imports `schedule_new_revisions`; calls `schedule_new_revisions`
- [[Reference/Modules/learnloop/adaptive_difficulty/relatedness_jobs|learnloop.adaptive_difficulty.relatedness_jobs]] — imports `schedule_reproposals`; calls `schedule_reproposals`
- [[Reference/Modules/learnloop/adaptive_difficulty/switches|learnloop.adaptive_difficulty.switches]] — imports `rating_tap_enabled`, `receipts_enabled`; calls `rating_tap_enabled`, `receipts_enabled`
- [[Reference/Modules/learnloop/ai/agent_harness|learnloop.ai.agent_harness]] — imports `is_agent_harness_profile`; calls `is_agent_harness_profile`
- [[Reference/Modules/learnloop/ai/plan_fallback|learnloop.ai.plan_fallback]] — imports `module`, `quiet`; calls `quiet`, `revoke_all`
- [[Reference/Modules/learnloop/ai/routing|learnloop.ai.routing]] — imports `is_embedding_profile`, `is_generation_profile`, `provider_for_task`, `ready_client_for_task`, `route_names`, `runtime_for_provider`; calls `is_embedding_profile`, `is_generation_profile`, `provider_for_task`, `ready_client_for_task`, `route_names`, `runtime_for_provider`
- [[Reference/Modules/learnloop/algorithm_versions|learnloop.algorithm_versions]] — imports `probe_router_on`; calls `probe_router_on`
- [[Reference/Modules/learnloop/clock|learnloop.clock]] — imports `utc_now_iso`; calls `utc_now_iso`
- [[Reference/Modules/learnloop/config/__init__|learnloop.config]] — imports `CODEX_PROVIDER_NAMES`
- [[Reference/Modules/learnloop/config/compat|learnloop.config.compat]] — imports `codex_profile_value`; calls `codex_profile_value`
- [[Reference/Modules/learnloop/content/authoring/source_exercise_import|learnloop.content.authoring.source_exercise_import]] — imports `CHECK_LEASE_SECONDS`, `pending_import_checks`, `recover_import_checks`; calls `pending_import_checks`, `recover_import_checks`
- [[Reference/Modules/learnloop/content/facet_identity/actions|learnloop.content.facet_identity.actions]] — imports `recover_interrupted_actions`; calls `recover_interrupted_actions`
- [[Reference/Modules/learnloop/content/pipeline/add_source|learnloop.content.pipeline.add_source]] — imports `reconcile_reading_builds`; calls `reconcile_reading_builds`
- [[Reference/Modules/learnloop/content/pipeline/jobs|learnloop.content.pipeline.jobs]] — imports `IngestJobManager`
- [[Reference/Modules/learnloop/content/pipeline/practice_publication|learnloop.content.pipeline.practice_publication]] — imports `publish_watched_practice`; calls `publish_watched_practice`
- [[Reference/Modules/learnloop/content/proposals/apply_protocol|learnloop.content.proposals.apply_protocol]] — imports `recover_apply_intents`; calls `recover_apply_intents`
- [[Reference/Modules/learnloop/daily_plan/learner_probe|learnloop.daily_plan.learner_probe]] — imports `requested`; calls `requested`
- [[Reference/Modules/learnloop/daily_plan/lesson_suggestion|learnloop.daily_plan.lesson_suggestion]] — imports `suggestions_enabled`; calls `suggestions_enabled`
- [[Reference/Modules/learnloop/daily_plan/policy|learnloop.daily_plan.policy]] — imports `mixture_active`; calls `mixture_active`
- [[Reference/Modules/learnloop/daily_plan/probe_continuation|learnloop.daily_plan.probe_continuation]] — imports `module`; calls `requested`
- [[Reference/Modules/learnloop/daily_plan/reading_choice|learnloop.daily_plan.reading_choice]] — imports `module`; calls `forget`
- [[Reference/Modules/learnloop/daily_plan/router_runtime|learnloop.daily_plan.router_runtime]] — imports `models_disabled`; calls `models_disabled`
- [[Reference/Modules/learnloop/db/migrate|learnloop.db.migrate]] — imports `applied_versions`, `discover_migrations`, `schema_is_current`; calls `applied_versions`, `discover_migrations`, `schema_is_current`
- [[Reference/Modules/learnloop/db/repositories|learnloop.db.repositories]] — imports `Repository`
- [[Reference/Modules/learnloop/diagnosis/probe_instance_generation|learnloop.diagnosis.probe_instance_generation]] — imports `pending_review_instance_ids`; calls `pending_review_instance_ids`
- [[Reference/Modules/learnloop/diagnosis/text_gaps/jobs|learnloop.diagnosis.text_gaps.jobs]] — imports `enqueue_learner_notes`, `pending_jobs`, `reconcile_hint_feedback`; calls `enqueue_learner_notes`, `pending_jobs`, `reconcile_hint_feedback`
- [[Reference/Modules/learnloop/figure_admission|learnloop.figure_admission]] — imports `help_kind_enabled`; calls `help_kind_enabled`
- [[Reference/Modules/learnloop/followup_run/jobs|learnloop.followup_run.jobs]] — imports `recover_pending_workflows`; calls `recover_pending_workflows`
- [[Reference/Modules/learnloop/followup_serve/queue|learnloop.followup_serve.queue]] — imports `pending_jobs`; calls `pending_jobs`
- [[Reference/Modules/learnloop/followup_serve/workflow|learnloop.followup_serve.workflow]] — imports `settle_open_when_off`; calls `settle_open_when_off`
- [[Reference/Modules/learnloop/goals/certification_cold_probe|learnloop.goals.certification_cold_probe]] — imports `schedule_certification_cold_probes`; calls `schedule_certification_cold_probes`
- [[Reference/Modules/learnloop/hints/map_builder|learnloop.hints.map_builder]] — imports `BackgroundBuilds`
- [[Reference/Modules/learnloop/hints/outcome|learnloop.hints.outcome]] — imports `reconcile_outcome_placements`; calls `reconcile_outcome_placements`
- [[Reference/Modules/learnloop/learner/facet_diagnostics|learnloop.learner.facet_diagnostics]] — imports `mastery_diagnostic_view`; calls `mastery_diagnostic_view`
- [[Reference/Modules/learnloop/learner/mastery|learnloop.learner.mastery]] — imports `display_mastery`; calls `display_mastery`
- [[Reference/Modules/learnloop/ops/startup|learnloop.ops.startup]] — imports `run_startup_maintenance`; calls `run_startup_maintenance`
- [[Reference/Modules/learnloop/ops/upgrades|learnloop.ops.upgrades]] — imports `complete_interrupted_activation`; calls `complete_interrupted_activation`
- [[Reference/Modules/learnloop/pads/emission|learnloop.pads.emission]] — imports `reconcile`; calls `reconcile`
- [[Reference/Modules/learnloop/reader/reader_authoring|learnloop.reader.reader_authoring]] — imports `adopt_reference_questions`; calls `adopt_reference_questions`
- [[Reference/Modules/learnloop/router_objective/goal_lifecycle|learnloop.router_objective.goal_lifecycle]] — imports `module`; calls `sweep`
- [[Reference/Modules/learnloop/router_objective_switches|learnloop.router_objective_switches]] — imports `workbench_is_open_item_on`; calls `workbench_is_open_item_on`
- [[Reference/Modules/learnloop/substrate/canonical_projection_rollout|learnloop.substrate.canonical_projection_rollout]] — imports `forget_fold_memo`, `refresh_canonical_projection_on_startup`; calls `forget_fold_memo`, `refresh_canonical_projection_on_startup`
- [[Reference/Modules/learnloop/substrate/passage_spans|learnloop.substrate.passage_spans]] — imports `initialize_on_open`; calls `initialize_on_open`
- [[Reference/Modules/learnloop/substrate/state_sync|learnloop.substrate.state_sync]] — imports `reconcile_practice_item_state`, `sync_vault_state`; calls `reconcile_practice_item_state`, `sync_vault_state`
- [[Reference/Modules/learnloop/teacher/service|learnloop.teacher.service]] — imports `lessons_active`; calls `lessons_active`
- [[Reference/Modules/learnloop/vault/hashes|learnloop.vault.hashes]] — imports `practice_item_hash`; calls `practice_item_hash`
- [[Reference/Modules/learnloop/vault/loader|learnloop.vault.loader]] — imports `CONTENT_FINGERPRINT_TTL_SECONDS`, `load_practice_item_file`, `load_vault`, `settled_load_vault`, `vault_content_fingerprint`; calls `load_practice_item_file`, `load_vault`, `settled_load_vault`, `vault_content_fingerprint`
- [[Reference/Modules/learnloop/vault/models|learnloop.vault.models]] — imports `LoadedVault`
- [[Reference/Modules/learnloop/vault/paths|learnloop.vault.paths]] — imports `VaultPaths`; calls `VaultPaths`
- [[Reference/Modules/learnloop/vault/repository|learnloop.vault.repository]] — imports `ConfigBehindDatabase`, `bind_vault_writes`, `open_vault_repository`, `refuse_config_behind_database`, `vault_writes`; calls `bind_vault_writes`, `open_vault_repository`, `refuse_config_behind_database`, `vault_writes`
- [[Reference/Modules/learnloop/version_floor|learnloop.version_floor]] — imports `BelowOldestSupported`
- [[Reference/Modules/learnloop_sidecar/background_jobs|learnloop_sidecar.background_jobs]] — imports `BackgroundJobs`
- [[Reference/Modules/learnloop_sidecar/check_hold|learnloop_sidecar.check_hold]] — imports `open_check`; calls `open_check`
- [[Reference/Modules/learnloop_sidecar/dto|learnloop_sidecar.dto]] — imports `to_camel`, `versioned`; calls `to_camel`, `versioned`
- [[Reference/Modules/learnloop_sidecar/errors|learnloop_sidecar.errors]] — imports `SidecarError`; calls `SidecarError`
- [[Reference/Modules/learnloop_sidecar/exam_grading|learnloop_sidecar.exam_grading]] — imports `ExamGradingManager`
- [[Reference/Modules/learnloop_sidecar/handlers/sessions|learnloop_sidecar.handlers.sessions]] — imports `draft_earlier_opened`, `draft_first_hint_progress`, `draft_hint_seen`, `draft_page_seen`, `draft_self_grade_disclosure`, `end_idle_sessions`; calls `draft_earlier_opened`, `draft_first_hint_progress`, `draft_hint_seen`, `draft_page_seen`, `draft_self_grade_disclosure`, `end_idle_sessions`
- [[Reference/Modules/learnloop_sidecar/lesson_boundaries|learnloop_sidecar.lesson_boundaries]] — imports `at_boundary`; calls `at_boundary`
- [[Reference/Modules/learnloop_sidecar/polled_jobs|learnloop_sidecar.polled_jobs]] — imports `interrupt_vault`; calls `interrupt_vault`
- [[Reference/Modules/learnloop_sidecar/post_attempt_worker|learnloop_sidecar.post_attempt_worker]] — imports `PostAttemptWorker`
- [[Reference/Modules/learnloop_sidecar/prefetch_runtime|learnloop_sidecar.prefetch_runtime]] — imports `notify`; calls `notify`
- [[Reference/Modules/learnloop_sidecar/request_origin|learnloop_sidecar.request_origin]] — imports `RequestOrigin`, `bump_for_host`; calls `bump_for_host`
- [[Reference/Modules/learnloop_sidecar/reveal_judgments|learnloop_sidecar.reveal_judgments]] — imports `module`; calls `sweep_at_open`
- [[Reference/Modules/learnloop_sidecar/section_questions|learnloop_sidecar.section_questions]] — imports `drain_owed_section_questions`; calls `drain_owed_section_questions`

### Platform and third-party dependencies

- Standard library: `__future__`, `collections`, `contextlib`, `dataclasses`, `json`, `logging`, `pathlib`, `sys`, `threading`, `time`, `typing`
- Third party: none imported directly

## Larger workflow participation

Use this module in context through:

- [[Initialize a Vault]]
- [[Start a Learning Cycle]]
- [[Import Canonical Sources]]
- [[Process Model Output]]
- [[Inspect Persistent State]]

Static participation evidence comes from [[Reference/Modules/learnloop_sidecar/handlers/adaptive_difficulty|learnloop_sidecar.handlers.adaptive_difficulty]], [[Reference/Modules/learnloop_sidecar/handlers/adherence|learnloop_sidecar.handlers.adherence]], [[Reference/Modules/learnloop_sidecar/handlers/adjudication|learnloop_sidecar.handlers.adjudication]], [[Reference/Modules/learnloop_sidecar/handlers/ai_providers|learnloop_sidecar.handlers.ai_providers]], [[Reference/Modules/learnloop_sidecar/handlers/animation|learnloop_sidecar.handlers.animation]] and 83 more.

The workflow notes own end-to-end sequencing; this reference owns only the module-level source map, contracts, and change surface.

## Tests that define behavior

- [tests/ad1_attempt_columns_helpers.py](../../../../../tests/ad1_attempt_columns_helpers.py) — direct import
- [tests/assessment_hold_helpers.py](../../../../../tests/assessment_hold_helpers.py) — direct import
- [tests/capture_desktop_helpers.py](../../../../../tests/capture_desktop_helpers.py) — direct import
- [tests/check_door_helpers.py](../../../../../tests/check_door_helpers.py) — direct import
- [tests/daily_plan_kill_switch_helpers.py](../../../../../tests/daily_plan_kill_switch_helpers.py) — direct import
- [tests/device_eligibility_helpers.py](../../../../../tests/device_eligibility_helpers.py) — direct import
- [tests/facet_reword_paths_helpers.py](../../../../../tests/facet_reword_paths_helpers.py) — direct import
- [tests/figures_help_helpers.py](../../../../../tests/figures_help_helpers.py) — direct import
- [tests/followup_fg1d_probe_shadow_helpers.py](../../../../../tests/followup_fg1d_probe_shadow_helpers.py) — direct import
- [tests/followup_journey_helpers.py](../../../../../tests/followup_journey_helpers.py) — direct import
- [tests/graph_editor_reads_helpers.py](../../../../../tests/graph_editor_reads_helpers.py) — direct import
- [tests/hint_h2a_review_helpers.py](../../../../../tests/hint_h2a_review_helpers.py) — direct import
- [tests/hint_h2a_review_round2_helpers.py](../../../../../tests/hint_h2a_review_round2_helpers.py) — direct import
- [tests/hint_h2b_review_helpers.py](../../../../../tests/hint_h2b_review_helpers.py) — direct import
- [tests/hint_telemetry_helpers.py](../../../../../tests/hint_telemetry_helpers.py) — direct import
- [tests/learner_pick_proposal_helpers.py](../../../../../tests/learner_pick_proposal_helpers.py) — direct import
- [tests/lesson_steps_ls6b_helpers.py](../../../../../tests/lesson_steps_ls6b_helpers.py) — direct import
- [tests/mobile_v2_plan_helpers.py](../../../../../tests/mobile_v2_plan_helpers.py) — direct import
- [tests/mobile_v3_probes_helpers.py](../../../../../tests/mobile_v3_probes_helpers.py) — direct import
- [tests/mobile_v4_reader_helpers.py](../../../../../tests/mobile_v4_reader_helpers.py) — direct import
- [tests/not_right_now_helpers.py](../../../../../tests/not_right_now_helpers.py) — direct import
- [tests/part_read_helpers.py](../../../../../tests/part_read_helpers.py) — direct import
- [tests/plan_determinism_helpers.py](../../../../../tests/plan_determinism_helpers.py) — direct import
- [tests/plan_first_transport_offer_grants_helpers.py](../../../../../tests/plan_first_transport_offer_grants_helpers.py) — direct import
- [tests/probe_router_authority_helpers.py](../../../../../tests/probe_router_authority_helpers.py) — direct import
- [tests/reader_ca1_as_printed_helpers.py](../../../../../tests/reader_ca1_as_printed_helpers.py) — direct import
- [tests/reader_ca2_codex_review_helpers.py](../../../../../tests/reader_ca2_codex_review_helpers.py) — direct import
- [tests/reader_rw3a_landing_helpers.py](../../../../../tests/reader_rw3a_landing_helpers.py) — direct import
- [tests/reader_workbench_rw2a_helpers.py](../../../../../tests/reader_workbench_rw2a_helpers.py) — direct import
- [tests/reading_path_fixtures.py](../../../../../tests/reading_path_fixtures.py) — direct import
- [tests/reading_request_sweep_helpers.py](../../../../../tests/reading_request_sweep_helpers.py) — direct import
- [tests/recap_fixtures.py](../../../../../tests/recap_fixtures.py) — direct import
- [tests/reread_safety_helpers.py](../../../../../tests/reread_safety_helpers.py) — direct import
- [tests/router_offer_log_helpers.py](../../../../../tests/router_offer_log_helpers.py) — direct import
- [tests/router_r2a_serving_helpers.py](../../../../../tests/router_r2a_serving_helpers.py) — direct import
- [tests/rw2b_fix10_base_sequence.py](../../../../../tests/rw2b_fix10_base_sequence.py) — direct import
- [tests/rw2b_fix11_base_sequence.py](../../../../../tests/rw2b_fix11_base_sequence.py) — direct import
- [tests/rw2c_base_sequence.py](../../../../../tests/rw2c_base_sequence.py) — direct import
- [tests/rw2c_state_parity.py](../../../../../tests/rw2c_state_parity.py) — direct import
- [tests/test_ad1_attempt_columns.py](../../../../../tests/test_ad1_attempt_columns.py) — direct import
  - `test_the_app_snapshot_names_the_client_switches_only_while_on`
  - `test_the_rating_tap_switch_stores_nothing`
- [tests/test_ad1_codex_rereview_fixes.py](../../../../../tests/test_ad1_codex_rereview_fixes.py) — direct import
  - `test_an_edit_during_a_preparation_prepares_the_new_revision_too`
- [tests/test_ad1_codex_review_fixes.py](../../../../../tests/test_ad1_codex_review_fixes.py) — direct import
  - `test_a_reload_prepares_the_revisions_published_since_the_last_load`
- [tests/test_ad1_fix_round4.py](../../../../../tests/test_ad1_fix_round4.py) — direct import
  - `test_a_same_vault_reload_adding_an_exam_scope_refuses_the_next_request_and_the_record`
- [tests/test_ad1_fix_round5.py](../../../../../tests/test_ad1_fix_round5.py) — direct import
  - `test_a_reload_while_protection_is_built_is_never_judged_by_the_vault_it_replaced`
- [tests/test_ad1_fix_round6.py](../../../../../tests/test_ad1_fix_round6.py) — direct import
  - `test_a_publication_paused_between_assignment_and_bump_is_never_admitted`
- [tests/test_ad23_contract.py](../../../../../tests/test_ad23_contract.py) — direct import
  - `test_the_sidecar_uptake_callback_answers_a_no_op_with_ad_off`
- [tests/test_ad23_fix_review.py](../../../../../tests/test_ad23_fix_review.py) — direct import
  - `test_the_offer_names_the_sections_other_question_and_its_answer_is_the_extra`
  - `test_the_sidecar_queues_a_serve_commission_after_the_serve`
- [tests/test_ad23_intent_compose.py](../../../../../tests/test_ad23_intent_compose.py) — direct import
  - `test_the_real_scheduler_lane_with_commitments`
- [tests/test_ad23_successor.py](../../../../../tests/test_ad23_successor.py) — direct import
- [tests/test_ad2_serving.py](../../../../../tests/test_ad2_serving.py) — direct import
  - `test_why_this_item_names_the_draw_that_chose_it`
- [tests/test_ad3_dose_arm.py](../../../../../tests/test_ad3_dose_arm.py) — direct import
  - `test_switch_off_is_todays_reader_exactly`
- [tests/test_adaptive_difficulty_ad1.py](../../../../../tests/test_adaptive_difficulty_ad1.py) — direct import
  - `test_ad1_switches_restore_predecessor`
- [tests/test_answer_door_sessions.py](../../../../../tests/test_answer_door_sessions.py) — direct import
- [tests/test_approach_map_replay.py](../../../../../tests/test_approach_map_replay.py) — direct import
- [tests/test_approach_maps.py](../../../../../tests/test_approach_maps.py) — direct import
- [tests/test_arcb_close_fixes.py](../../../../../tests/test_arcb_close_fixes.py) — direct import
  - `test_a_figure_authors_one_word_unsupported_kind_never_leaves_through_why`
- [tests/test_canonical_projection_fold_skip.py](../../../../../tests/test_canonical_projection_fold_skip.py) — direct import
  - `test_a_sidecar_reload_after_nothing_happened_skips_the_fold`
- [tests/test_canonical_projection_rollout.py](../../../../../tests/test_canonical_projection_rollout.py) — direct import
  - `test_fresh_startup_stamps_a_silent_projection_baseline_once`
  - `test_projection_upgrade_stays_silent_while_vault_has_no_attempts`
  - `test_startup_records_one_recalibration_for_an_unstamped_practised_vault`
- [tests/test_carried_valuation_lifecycle.py](../../../../../tests/test_carried_valuation_lifecycle.py) — direct import
  - `test_closing_the_sidecar_stops_and_joins_its_vaults_carries`
- [tests/test_certification_serving_reservation.py](../../../../../tests/test_certification_serving_reservation.py) — direct import
  - `test_a_full_list_pick_cannot_choose_the_reserved_question_because_it_is_not_listed`
  - `test_dead_by_date_matches_the_no_reservation_rows`
  - `test_dead_by_date_reads_agree_across_lazy_housekeeping`
  - `test_the_phone_list_withholds_the_reserved_question`
- [tests/test_chatgpt_plan_sidecar.py](../../../../../tests/test_chatgpt_plan_sidecar.py) — direct import
  - `test_cancel_and_failure_are_reported`
  - `test_resume_clears_a_pause`
  - `test_settings_payload_lists_plan_profiles_and_their_routes`
  - `test_sign_in_from_the_desktop_without_a_vault`
- [tests/test_check_door_scope.py](../../../../../tests/test_check_door_scope.py) — direct import
  - `test_an_abandoned_check_is_reachable_after_a_restart_and_resolves`
- [tests/test_compare_table_quotes_and_provenance.py](../../../../../tests/test_compare_table_quotes_and_provenance.py) — direct import
- [tests/test_config_refactor.py](../../../../../tests/test_config_refactor.py) — direct import
  - `test_legacy_codex_is_input_only_and_sidecar_does_not_reexport_it`
- [tests/test_daily_loop_lo_lifecycle_serving.py](../../../../../tests/test_daily_loop_lo_lifecycle_serving.py) — direct import
- [tests/test_daily_loop_reader_retire.py](../../../../../tests/test_daily_loop_reader_retire.py) — direct import
  - `test_sidecar_retire_takes_the_card_out_of_today`
- [tests/test_daily_loop_reentry_break.py](../../../../../tests/test_daily_loop_reentry_break.py) — direct import
- [tests/test_daily_loop_reentry_cap.py](../../../../../tests/test_daily_loop_reentry_cap.py) — direct import
- [tests/test_daily_loop_reference_adoption.py](../../../../../tests/test_daily_loop_reference_adoption.py) — direct import
  - `test_adoption_kill_switch_restores_baseline_and_keeps_adopted_cards`
  - `test_sidecar_reload_adopts_and_today_serves_it`
- [tests/test_daily_loop_start_minutes.py](../../../../../tests/test_daily_loop_start_minutes.py) — direct import
- [tests/test_daily_plan_composition.py](../../../../../tests/test_daily_plan_composition.py) — direct import
  - `test_an_empty_stuck_answer_on_a_plan_item_is_done_and_labelled_daily_plan`
- [tests/test_daily_plan_kill_switch.py](../../../../../tests/test_daily_plan_kill_switch.py) — direct import
  - `test_headline_switch_hides_only_the_headline`
  - `test_plan_off_rows_serve_the_open_queue_whatever_the_router`
- [tests/test_daily_plan_reading.py](../../../../../tests/test_daily_plan_reading.py) — direct import
- [tests/test_daily_plan_reentry.py](../../../../../tests/test_daily_plan_reentry.py) — direct import
  - `test_the_reentry_panel_is_survival_first_with_no_overdue_count_or_streak`
  - `test_with_the_plan_off_the_dl0_queue_cap_still_applies_and_with_it_on_the_list_is_whole`
- [tests/test_daily_plan_review_regressions.py](../../../../../tests/test_daily_plan_review_regressions.py) — direct import
  - `test_f13_a_pick_ignores_a_used_or_unshown_offer`
  - `test_f5_plan_rpcs_finalize_no_offer_and_picks_keep_the_list_offer`
- [tests/test_daily_plan_rpc.py](../../../../../tests/test_daily_plan_rpc.py) — direct import
- [tests/test_data_capture_a1_prefilter.py](../../../../../tests/test_data_capture_a1_prefilter.py) — direct import
  - `test_todays_offer_links_its_builds_receipt_with_every_gate`
- [tests/test_data_capture_codex_review.py](../../../../../tests/test_data_capture_codex_review.py) — direct import
  - `test_f8_an_offers_receipt_commits_in_its_decisions_transaction`
- [tests/test_decider_landing.py](../../../../../tests/test_decider_landing.py) — direct import
- [tests/test_device_eligibility.py](../../../../../tests/test_device_eligibility.py) — direct import
  - `test_a_presentation_committed_on_the_phone_resumes_on_the_desktop`
  - `test_what_the_phone_left_for_the_desktop_is_held_back_from_its_next_build`
- [tests/test_diagnosis_async_router.py](../../../../../tests/test_diagnosis_async_router.py) — direct import
- [tests/test_diagnosis_card.py](../../../../../tests/test_diagnosis_card.py) — direct import
- [tests/test_dialogue_causal_join.py](../../../../../tests/test_dialogue_causal_join.py) — direct import
  - `test_submit_eliciting_response_sidecar_method`
- [tests/test_embedding_route_isolation.py](../../../../../tests/test_embedding_route_isolation.py) — direct import
  - `test_disabled_embedding_route_does_not_fail_settings_health`
  - `test_settings_health_checks_each_profile_of_a_pf_list_route`
  - `test_settings_health_checks_each_route_under_its_own_task`
  - `test_sidecar_never_offers_or_persists_an_embedding_profile_for_generation`
- [tests/test_empty_first_build.py](../../../../../tests/test_empty_first_build.py) — direct import
- [tests/test_evidence_reading_successor.py](../../../../../tests/test_evidence_reading_successor.py) — direct import
- [tests/test_evsi_router_composition.py](../../../../../tests/test_evsi_router_composition.py) — direct import
- [tests/test_exam_protection_identity.py](../../../../../tests/test_exam_protection_identity.py) — direct import
  - `test_f15_the_plans_reading_step_never_offers_held_out_material_in_either_order`
  - `test_identity_rereview_f3_the_running_app_records_hand_edited_exam_membership`
- [tests/test_exam_protection_review.py](../../../../../tests/test_exam_protection_review.py) — direct import
  - `test_the_exam_screen_stops_serving_an_item_exposed_mid_exam_and_refuses_its_answer`
- [tests/test_facet_identity_actions.py](../../../../../tests/test_facet_identity_actions.py) — direct import
  - `test_the_sidecar_finishes_an_interrupted_merge_when_it_opens_the_vault`
- [tests/test_facet_rewords.py](../../../../../tests/test_facet_rewords.py) — direct import
  - `test_the_facet_inspector_shows_the_version_history_and_undoes_a_reword`
- [tests/test_facet_state_write_on_change.py](../../../../../tests/test_facet_state_write_on_change.py) — direct import
  - `test_a_sidecar_reload_after_nothing_happened_writes_nothing_to_the_facet_tables`
- [tests/test_followup_codex_review.py](../../../../../tests/test_followup_codex_review.py) — direct import
  - `test_f7_next_through_the_sidecar_after_the_switch`
- [tests/test_followup_fg1c_r1_exposure_independence.py](../../../../../tests/test_followup_fg1c_r1_exposure_independence.py) — direct import
- [tests/test_followup_journey.py](../../../../../tests/test_followup_journey.py) — direct import
  - `test_with_no_plan_a_ready_probe_heads_todays_queue`
  - `test_with_the_switch_off_nothing_changes_in_the_feedback`
  - `test_with_the_switch_off_the_replies_match_the_predecessor`
- [tests/test_followup_next_matrix.py](../../../../../tests/test_followup_next_matrix.py) — direct import
- [tests/test_followup_rival_factor.py](../../../../../tests/test_followup_rival_factor.py) — direct import
  - `test_an_answered_probe_moves_the_same_measurement_with_or_without_a_mapped_repair`
- [tests/test_goal_scope_material.py](../../../../../tests/test_goal_scope_material.py) — direct import
- [tests/test_grading_echo.py](../../../../../tests/test_grading_echo.py) — direct import
  - `test_the_learner_sees_a_plain_retryable_refusal_with_no_ids`
- [tests/test_graph_editor_reads.py](../../../../../tests/test_graph_editor_reads.py) — direct import
- [tests/test_help_assist_work_md_migration.py](../../../../../tests/test_help_assist_work_md_migration.py) — direct import
- [tests/test_hint_authored_reveal_ruling.py](../../../../../tests/test_hint_authored_reveal_ruling.py) — direct import
- [tests/test_hint_blind.py](../../../../../tests/test_hint_blind.py) — direct import
  - `test_the_blind_prompt_of_a_hinted_attempt_carries_no_hint_map_placement_or_state`
- [tests/test_hint_discriminating.py](../../../../../tests/test_hint_discriminating.py) — direct import
  - `test_the_answer_is_an_assist_row_that_moves_nothing_and_never_reaches_the_grader`
- [tests/test_hint_evidence.py](../../../../../tests/test_hint_evidence.py) — direct import
- [tests/test_hint_feedback_texts.py](../../../../../tests/test_hint_feedback_texts.py) — direct import
- [tests/test_hint_h2a_review.py](../../../../../tests/test_hint_h2a_review.py) — direct import
- [tests/test_hint_h2b_review.py](../../../../../tests/test_hint_h2b_review.py) — direct import
  - `test_f4_a_reply_whose_job_never_committed_is_queued_by_the_sweep_and_at_open`
  - `test_f5_a_placement_never_scheduled_is_resumed_when_the_vault_opens`
- [tests/test_hint_kill_switch.py](../../../../../tests/test_hint_kill_switch.py) — direct import
  - `test_a_disabled_request_leaves_the_vault_exactly_as_if_never_made`
  - `test_adaptive_off_answers_disabled_writes_nothing_and_asks_nobody`
  - `test_h2b_outcome_placement_follows_the_adaptive_kill_switch`
  - `test_h2b_set_help_style_writes_the_one_stored_preference_and_reloads`
  - `test_h2b_the_app_snapshot_through_the_sidecar_carries_no_hints_key_when_off`
  - `test_no_hint_request_reaches_a_model_during_a_diagnostic_block`
  - `test_the_served_item_and_its_cold_check_fields_are_unchanged_by_the_switch`
- [tests/test_hint_outcome.py](../../../../../tests/test_hint_outcome.py) — direct import
- [tests/test_hint_report.py](../../../../../tests/test_hint_report.py) — direct import
- [tests/test_hint_service.py](../../../../../tests/test_hint_service.py) — direct import
  - `test_a_job_of_another_vault_is_never_delivered_after_a_switch`
  - `test_a_malformed_request_answers_its_job_with_a_validation_error`
  - `test_the_request_is_a_job_and_the_read_that_returns_it_shows_it`
  - `test_with_no_draft_in_the_request_the_session_checkpoints_draft_is_read`
- [tests/test_hint_telemetry.py](../../../../../tests/test_hint_telemetry.py) — direct import
- [tests/test_host_queue_revision.py](../../../../../tests/test_host_queue_revision.py) — direct import
  - `test_a_desktop_session_reply_is_unchanged_until_the_session_leaves_it`
- [tests/test_hypothesis_marks.py](../../../../../tests/test_hypothesis_marks.py) — direct import
  - `test_off_means_no_key_no_rows_and_the_same_replies`
  - `test_with_no_causes_on_the_attempt_the_bundle_has_no_key`
- [tests/test_idle_session_limit.py](../../../../../tests/test_idle_session_limit.py) — direct import
  - `test_opening_the_vault_as_primary_ends_a_session_idle_past_the_limit`
- [tests/test_ignition_step_is_the_plans_own_next_step.py](../../../../../tests/test_ignition_step_is_the_plans_own_next_step.py) — direct import
  - `test_reading_the_ignition_card_records_nothing_and_pressing_it_is_the_plans_recorded_serve`
- [tests/test_ih6_workbench_open_item.py](../../../../../tests/test_ih6_workbench_open_item.py) — direct import
  - `test_the_desktop_learns_the_switch_from_its_config_only_while_on`
- [tests/test_ingest_jobs.py](../../../../../tests/test_ingest_jobs.py) — direct import
  - `test_batch_completion_triggers_one_vault_reload`
- [tests/test_ingest_latency_journey.py](../../../../../tests/test_ingest_latency_journey.py) — direct import
  - `test_synthetic_markdown_import_reaches_ready_library_and_outline`
- [tests/test_ingest_vault_switch.py](../../../../../tests/test_ingest_vault_switch.py) — direct import
  - `test_a_vault_switch_drains_the_new_vault_and_claims_nothing_more_in_the_old`
- [tests/test_instrument_servability_journeys.py](../../../../../tests/test_instrument_servability_journeys.py) — direct import
- [tests/test_integration_daily_loop_field.py](../../../../../tests/test_integration_daily_loop_field.py) — direct import
  - `test_adopted_reader_card_is_untested_on_the_map_with_no_outcome_row`
- [tests/test_intent_fix_round4.py](../../../../../tests/test_intent_fix_round4.py) — direct import
  - `test_f15_the_probe_contract_carries_the_diagnostic_variant`
- [tests/test_intent_orchestrator_rulings.py](../../../../../tests/test_intent_orchestrator_rulings.py) — direct import
- [tests/test_intent_rpc.py](../../../../../tests/test_intent_rpc.py) — direct import
- [tests/test_judge_routes.py](../../../../../tests/test_judge_routes.py) — direct import
  - `test_grading_providers_and_settings_health_ignore_judgment_routes`
- [tests/test_k1_unreadable_adapters.py](../../../../../tests/test_k1_unreadable_adapters.py) — direct import
  - `test_a_method_that_reads_no_exam_material_is_unaffected`
  - `test_the_sidecar_answers_a_typed_error_where_exam_material_is_read`
- [tests/test_keep_local_retired.py](../../../../../tests/test_keep_local_retired.py) — direct import
- [tests/test_knowledge_map_text_neighbors.py](../../../../../tests/test_knowledge_map_text_neighbors.py) — direct import
  - `test_render_never_calls_a_model_or_writes`
- [tests/test_learner_text_gaps_flow.py](../../../../../tests/test_learner_text_gaps_flow.py) — direct import
  - `test_the_sidecar_queues_the_reading_and_the_overlay_shows_it_with_undo`
- [tests/test_learner_text_gaps_review.py](../../../../../tests/test_learner_text_gaps_review.py) — direct import
  - `test_f16_a_removed_edge_reloads_once_and_bumps_nothing`
- [tests/test_lesson_list_positions.py](../../../../../tests/test_lesson_list_positions.py) — direct import
  - `test_a_lesson_on_a_topic_a_begun_check_covers_names_nothing_on_the_phone_or_the_lessons_off_list`
- [tests/test_lesson_reply_priming.py](../../../../../tests/test_lesson_reply_priming.py) — direct import
  - `test_a_short_check_served_through_the_desktops_item_serve_gets_no_line_and_no_reworded_banner`
  - `test_the_check_once_banner_and_the_withdrawal_message_name_a_lesson_reply_only_when_sufficient_alone`
  - `test_the_line_read_leaves_an_open_cold_follow_up_open`
  - `test_the_re_read_words_the_check_once_banner_for_its_answer_now_both_ways`
- [tests/test_lp_claim_fixes_review.py](../../../../../tests/test_lp_claim_fixes_review.py) — direct import
  - `test_f6_get_feedback_attaches_the_line_to_the_resolving_review_only`
- [tests/test_mcp_runtime.py](../../../../../tests/test_mcp_runtime.py) — direct import
  - `test_a_second_process_serves_the_vault_beside_the_desktop_sidecar`
- [tests/test_mobile_handoff.py](../../../../../tests/test_mobile_handoff.py) — direct import
- [tests/test_mobile_jobs.py](../../../../../tests/test_mobile_jobs.py) — direct import
  - `test_the_submission_endpoint_covers_a_desktops_submissions`
- [tests/test_mobile_rpc.py](../../../../../tests/test_mobile_rpc.py) — direct import
  - `test_the_desktops_offer_under_a_plan_is_still_full_list`
- [tests/test_mobile_two_process.py](../../../../../tests/test_mobile_two_process.py) — direct import
  - `test_the_desktop_and_the_host_coexist_with_no_lost_writes`
  - `test_the_phone_and_the_desktop_take_turns_on_one_plan`
- [tests/test_mobile_v2_followup.py](../../../../../tests/test_mobile_v2_followup.py) — direct import
  - `test_f3_a_phone_miss_opens_its_workflow_held_under_the_phones_surface`
- [tests/test_mobile_v3_carried.py](../../../../../tests/test_mobile_v3_carried.py) — direct import
  - `test_an_items_own_hint_revealed_on_the_phone_records_the_phones_surface_and_the_desktops_stays_practice`
- [tests/test_mobile_v3_probes.py](../../../../../tests/test_mobile_v3_probes.py) — direct import
  - `test_g10_a_phone_admission_is_one_transaction_with_its_cap_count`
- [tests/test_mobile_v4_plan.py](../../../../../tests/test_mobile_v4_plan.py) — direct import
- [tests/test_not_right_now_is_honoured_by_serving.py](../../../../../tests/test_not_right_now_is_honoured_by_serving.py) — direct import
- [tests/test_not_right_now_settles_its_question.py](../../../../../tests/test_not_right_now_settles_its_question.py) — direct import
- [tests/test_one_ai_ok.py](../../../../../tests/test_one_ai_ok.py) — direct import
- [tests/test_owner_capture_1025.py](../../../../../tests/test_owner_capture_1025.py) — direct import
- [tests/test_part_read_first_set.py](../../../../../tests/test_part_read_first_set.py) — direct import
  - `test_a_section_finished_on_the_phone_after_its_part_read_claims_only_the_rest_on_the_desktop`
  - `test_reading_on_the_phone_is_saved_there_and_its_first_set_is_written_by_the_desktop`
  - `test_the_desktop_claims_the_phones_reading_when_it_starts`
- [tests/test_pinned_draws.py](../../../../../tests/test_pinned_draws.py) — direct import
- [tests/test_placement_opening_probes.py](../../../../../tests/test_placement_opening_probes.py) — direct import
  - `test_an_in_progress_opening_episode_serves_no_probe_and_is_not_parked`
- [tests/test_placement_sidecar.py](../../../../../tests/test_placement_sidecar.py) — direct import
- [tests/test_plan_first_transport.py](../../../../../tests/test_plan_first_transport.py) — direct import
  - `test_a_background_jobs_offer_reaches_the_read_that_finds_it_done`
  - `test_f4_grants_are_per_vault_per_offer_and_the_env_grant_is_the_cli_commands_only`
  - `test_f8_an_error_that_is_not_a_sidecar_error_keeps_the_offer`
  - `test_f9_refused_codex_profiles_are_not_offered_as_grading_providers`
  - `test_rr_f1_the_connection_status_never_offers_and_shows_a_granted_build`
  - `test_rr_f3_the_plan_status_lists_the_sessions_grants_for_a_lasting_stop`
  - `test_the_sidecar_attaches_the_typed_hint_and_ai_use_fallback_records_the_choice`
- [tests/test_plan_first_transport_grant_scope.py](../../../../../tests/test_plan_first_transport_grant_scope.py) — direct import
  - `test_a_hint_job_started_in_the_request_carries_its_grant_and_a_background_one_does_not`
  - `test_startup_recovery_of_import_key_checks_never_uses_the_grant`
  - `test_the_edit_recheck_never_uses_the_grant`
- [tests/test_plan_first_transport_offer_grants_r5.py](../../../../../tests/test_plan_first_transport_offer_grants_r5.py) — direct import
- [tests/test_plan_first_transport_today_quiet.py](../../../../../tests/test_plan_first_transport_today_quiet.py) — direct import
  - `test_opening_today_never_asks_and_using_teach_back_still_does`
- [tests/test_pr4_superseded_claims_landing.py](../../../../../tests/test_pr4_superseded_claims_landing.py) — direct import
  - `test_landing_i_a_too_easy_retirement_during_a_session`
- [tests/test_practice_index_adapters.py](../../../../../tests/test_practice_index_adapters.py) — direct import
  - `test_sidecar_rpcs`
- [tests/test_probe_block_end_for_answer.py](../../../../../tests/test_probe_block_end_for_answer.py) — direct import
- [tests/test_protection_surface_matrix.py](../../../../../tests/test_protection_surface_matrix.py) — direct import
- [tests/test_provenance.py](../../../../../tests/test_provenance.py) — direct import
  - `test_each_sidecar_rpc_runs_under_a_trace_of_its_own`
- [tests/test_queue_revision_after_applying_jobs.py](../../../../../tests/test_queue_revision_after_applying_jobs.py) — direct import
  - `test_watcher_and_job_publish_the_same_new_practice_once`
- [tests/test_re0_capture.py](../../../../../tests/test_re0_capture.py) — direct import
  - `test_the_sidecar_carries_active_seconds_into_the_attempt_beside_its_latency`
- [tests/test_reader_ca1_as_printed.py](../../../../../tests/test_reader_ca1_as_printed.py) — direct import
  - `test_a_card_written_from_a_photo_shows_the_photo_outside_a_check`
  - `test_a_purged_photo_is_not_offered`
  - `test_an_item_with_no_page_and_no_photo_shows_nothing`
  - `test_the_draft_keeps_page_seen_under_its_retry_key`
  - `test_without_the_original_the_geometry_is_kept_and_nothing_is_drawn`
- [tests/test_reader_ca1_codex_review.py](../../../../../tests/test_reader_ca1_codex_review.py) — direct import
  - `test_a_page_known_without_a_box_offers_the_original_page_and_no_substitute_crop`
- [tests/test_reader_ca2_astra_handoff_recovery.py](../../../../../tests/test_reader_ca2_astra_handoff_recovery.py) — direct import
  - `test_after_a_restart_the_reader_still_reads_the_answer_box_s_questions`
- [tests/test_reader_ca2_codex_review.py](../../../../../tests/test_reader_ca2_codex_review.py) — direct import
  - `test_an_earlier_attempt_opened_before_submit_costs_one_hint_across_a_restart`
- [tests/test_reader_ca2_one_ask.py](../../../../../tests/test_reader_ca2_one_ask.py) — direct import
  - `test_panel_off_the_sidecar_asks_as_before`
  - `test_the_snapshot_carries_the_panel`
- [tests/test_reader_pdf_selection.py](../../../../../tests/test_reader_pdf_selection.py) — direct import
  - `test_a_reading_held_back_by_rule_4_is_withheld_whole`
  - `test_the_reader_is_told_which_passages_are_held_out`
- [tests/test_reader_quick_check_failed.py](../../../../../tests/test_reader_quick_check_failed.py) — direct import
- [tests/test_reader_rd4_carried_and_proposals.py](../../../../../tests/test_reader_rd4_carried_and_proposals.py) — direct import
- [tests/test_reader_rd4_submission.py](../../../../../tests/test_reader_rd4_submission.py) — direct import
- [tests/test_reader_rd7_unlocated_marker.py](../../../../../tests/test_reader_rd7_unlocated_marker.py) — direct import
- [tests/test_reader_rd7a_inline_checks.py](../../../../../tests/test_reader_rd7a_inline_checks.py) — direct import
  - `test_a_crash_after_the_attempt_and_before_the_close_is_recovered_with_that_attempt`
  - `test_a_restart_reopens_the_open_card_with_its_veils`
  - `test_rd7_4_every_candidate_of_an_lo_check_is_charged_from_the_set_begin_froze`
  - `test_rd7_65_an_opening_is_charged_to_a_candidate_made_after_begin`
  - `test_rd7_74_a_check_not_due_yet_is_refused_before_a_session_starts`
- [tests/test_reader_rd7b_check_session.py](../../../../../tests/test_reader_rd7b_check_session.py) — direct import
- [tests/test_reader_recap.py](../../../../../tests/test_reader_recap.py) — direct import
  - `test_switched_off_opening_writes_nothing_and_the_recap_rpcs_refuse`
  - `test_the_kill_switches_default_on_and_the_config_dto_names_them`
- [tests/test_reader_recap_review.py](../../../../../tests/test_reader_recap_review.py) — direct import
  - `test_f10_inquiry_off_refuses_every_recap_rpc_and_names_no_switch`
- [tests/test_reader_rw4b_admission_idempotency.py](../../../../../tests/test_reader_rw4b_admission_idempotency.py) — direct import
- [tests/test_reader_rw4b_fix6.py](../../../../../tests/test_reader_rw4b_fix6.py) — direct import
- [tests/test_reader_seen_passages.py](../../../../../tests/test_reader_seen_passages.py) — direct import
  - `test_an_exact_alias_carries_a_seen_passage_to_a_reread_and_a_changed_one_does_not`
  - `test_the_passages_survive_a_restart_and_later_reports_union_with_them`
- [tests/test_reader_wrap_up.py](../../../../../tests/test_reader_wrap_up.py) — direct import
  - `test_the_card_off_leaves_wrap_up_on_its_own_switch`
- [tests/test_refusal_records.py](../../../../../tests/test_refusal_records.py) — direct import
  - `test_past_bug_b2_no_decider_routed_now_leaves_a_record`
- [tests/test_regrade_contract_replay.py](../../../../../tests/test_regrade_contract_replay.py) — direct import
  - `test_case1_a_contest_of_a_model_grade_above_its_original_maximum_looks_again`
- [tests/test_regrade_contract_successor.py](../../../../../tests/test_regrade_contract_successor.py) — direct import
- [tests/test_request_origin.py](../../../../../tests/test_request_origin.py) — direct import
  - `test_acting_as_restores_the_origin_after_a_refused_call`
  - `test_each_context_keeps_its_own_origin`
- [tests/test_required_method_round3_review.py](../../../../../tests/test_required_method_round3_review.py) — direct import
- [tests/test_reread_safety.py](../../../../../tests/test_reread_safety.py) — direct import
  - `test_f5_a_legacy_saved_place_after_a_reread_with_no_alias_falls_back_to_the_history`
  - `test_f5_a_legacy_saved_place_on_a_book_read_once_is_on_its_reading`
  - `test_f5_a_legacy_saved_place_with_an_unknown_reading_falls_back_to_the_history`
  - `test_rereview_f10_a_place_is_translated_onto_the_reading_the_reader_has_open`
  - `test_source_conflicts_open_the_span_they_cite_never_another_block`
  - `test_the_saved_reading_place_translates_through_the_aliases`
- [tests/test_reveal_feedback_review.py](../../../../../tests/test_reveal_feedback_review.py) — direct import
  - `test_the_held_response_through_the_handler_carries_no_quote`
- [tests/test_reveal_verdict_knowledge.py](../../../../../tests/test_reveal_verdict_knowledge.py) — direct import
  - `test_a_reload_during_a_sweep_starts_no_second_sweep`
- [tests/test_reveal_verdicts.py](../../../../../tests/test_reveal_verdicts.py) — direct import
  - `test_a_shown_reply_is_judged_off_the_reply_and_an_open_one_at_the_next_open`
- [tests/test_ro0_codex_review.py](../../../../../tests/test_ro0_codex_review.py) — direct import
  - `test_f3_a_list_that_served_no_head_still_decides_nothing_and_reads_no_ad`
  - `test_f3_a_served_offer_keeps_its_candidates_ad_numbers`
- [tests/test_ro0_codex_verify.py](../../../../../tests/test_ro0_codex_verify.py) — direct import
  - `test_r1_a_source_opening_stands_whatever_its_initiators_receipt_meets`
- [tests/test_ro0_gate.py](../../../../../tests/test_ro0_gate.py) — direct import
- [tests/test_ro0_row11_goal_lifecycle.py](../../../../../tests/test_ro0_row11_goal_lifecycle.py) — direct import
  - `test_the_sidecar_sweeps_at_load`
- [tests/test_ro0_row4_exposure_initiator.py](../../../../../tests/test_ro0_row4_exposure_initiator.py) — direct import
  - `test_the_span_view_handler_records_the_mapped_initiator`
- [tests/test_ro0_rows7_8_sessions.py](../../../../../tests/test_ro0_rows7_8_sessions.py) — direct import
- [tests/test_ro4_goals.py](../../../../../tests/test_ro4_goals.py) — direct import
- [tests/test_router_outcomes.py](../../../../../tests/test_router_outcomes.py) — direct import
  - `test_the_replayer_rebuilds_router_outcomes_deterministically_with_no_model_call`
- [tests/test_router_probe_ties.py](../../../../../tests/test_router_probe_ties.py) — direct import
- [tests/test_router_r1_composition.py](../../../../../tests/test_router_r1_composition.py) — direct import
- [tests/test_router_r2a_serving.py](../../../../../tests/test_router_r2a_serving.py) — direct import
  - `test_a_saved_drafts_presentation_survives_a_restart_and_binds_at_submit`
- [tests/test_router_r2b_serving.py](../../../../../tests/test_router_r2b_serving.py) — direct import
  - `test_a_read_leaves_the_decision_open_and_a_serve_decides_it`
- [tests/test_rw2c_switch_off.py](../../../../../tests/test_rw2c_switch_off.py) — direct import
  - `test_each_switch_off_drops_only_its_own_part`
  - `test_switched_on_the_same_sequence_carries_rw2c`
- [tests/test_secondary_attach.py](../../../../../tests/test_secondary_attach.py) — direct import
  - `test_a_change_during_a_slow_load_is_in_the_snapshot_and_the_window_starts_after_it`
  - `test_a_directory_alias_does_not_hide_a_truncated_source_sets_file_from_the_sidecar`
  - `test_a_failed_refresh_is_retried_by_every_later_request`
  - `test_a_source_sets_file_that_stays_truncated_is_refused_not_published`
  - `test_a_source_sets_rewrite_during_the_load_never_publishes_empty_protection`
  - `test_content_fingerprint_reload_within_the_freshness_bound`
  - `test_load_secondary_writes_nothing_where_load_writes`
  - `test_queue_revision_invalidates_a_recent_secondary_snapshot`
  - `test_reload_and_switch_of_a_secondary_stay_secondary`
  - `test_retargeting_a_directory_link_between_two_fingerprinted_directories_reloads`
  - `test_secondary_handlers_still_write`
  - `test_secondary_never_creates_a_missing_database`
  - `test_secondary_refusals_for_unbuilt_modes`
  - `test_secondary_refuses_a_schema_it_would_have_to_migrate`
- [tests/test_section_done_before_build.py](../../../../../tests/test_section_done_before_build.py) — direct import
- [tests/test_section_end.py](../../../../../tests/test_section_end.py) — direct import
- [tests/test_section_question_parts.py](../../../../../tests/test_section_question_parts.py) — direct import
  - `test_queue_revision_reload_sees_each_part_before_the_job_finishes`
- [tests/test_serve_eligibility_review.py](../../../../../tests/test_serve_eligibility_review.py) — direct import
- [tests/test_session_ownership.py](../../../../../tests/test_session_ownership.py) — direct import
- [tests/test_sidecar_adjudication.py](../../../../../tests/test_sidecar_adjudication.py) — direct import
- [tests/test_sidecar_contract.py](../../../../../tests/test_sidecar_contract.py) — direct import
  - `test_configured_manual_grading_is_ready`
- [tests/test_sidecar_exams.py](../../../../../tests/test_sidecar_exams.py) — direct import
  - `test_exam_submit_advances_before_background_grade_finishes`
  - `test_finished_report_carries_per_item_feedback_and_repairs`
- [tests/test_sidecar_goals.py](../../../../../tests/test_sidecar_goals.py) — direct import
- [tests/test_sidecar_item_authoring.py](../../../../../tests/test_sidecar_item_authoring.py) — direct import
  - `test_retire_rpc_updates_cached_vault_without_global_reload`
- [tests/test_sidecar_item_presentation.py](../../../../../tests/test_sidecar_item_presentation.py) — direct import
- [tests/test_sidecar_measurement.py](../../../../../tests/test_sidecar_measurement.py) — direct import
  - `test_generate_commissioning_practice_treats_an_empty_queue_as_success`
- [tests/test_sidecar_stops_serving.py](../../../../../tests/test_sidecar_stops_serving.py) — direct import
- [tests/test_sidecar_trace_and_clarification.py](../../../../../tests/test_sidecar_trace_and_clarification.py) — direct import
- [tests/test_sidecar_transport.py](../../../../../tests/test_sidecar_transport.py) — direct import
  - `test_duplicate_method_registration_fails_loudly`
  - `test_unexpected_handler_failure_marks_the_commit_outcome_unknown`
- [tests/test_source_exercise_import.py](../../../../../tests/test_source_exercise_import.py) — direct import
  - `test_the_sidecar_resumes_pending_checks_at_startup`
- [tests/test_sqlite_wal.py](../../../../../tests/test_sqlite_wal.py) — direct import
  - `test_sidecar_needs_a_writable_vault_and_says_so`
- [tests/test_state_sync_scheduling_race.py](../../../../../tests/test_state_sync_scheduling_race.py) — direct import
  - `test_incremental_watch_refresh_keeps_an_attempt_committed_after_its_read`
- [tests/test_stuck_prompt.py](../../../../../tests/test_stuck_prompt.py) — direct import
  - `test_the_draft_checkpoint_keeps_the_stuck_marker_across_a_restart`
- [tests/test_teacher_te1b_suggestions.py](../../../../../tests/test_teacher_te1b_suggestions.py) — direct import
  - `test_without_the_decision_log_the_desktop_config_has_no_suggestions`
- [tests/test_teacher_te2_sidecar.py](../../../../../tests/test_teacher_te2_sidecar.py) — direct import
  - `test_the_config_carries_the_te2_key_with_lessons`
- [tests/test_teacher_te6_delayed_check_walk.py](../../../../../tests/test_teacher_te6_delayed_check_walk.py) — direct import
- [tests/test_teacher_te8a_sidecar_boundaries.py](../../../../../tests/test_teacher_te8a_sidecar_boundaries.py) — direct import
- [tests/test_upgrades.py](../../../../../tests/test_upgrades.py) — direct import
- [tests/test_ux11_html_extraction.py](../../../../../tests/test_ux11_html_extraction.py) — direct import
- [tests/test_ux2_source_macros.py](../../../../../tests/test_ux2_source_macros.py) — direct import
- [tests/test_ux_phase1_connect_ai.py](../../../../../tests/test_ux_phase1_connect_ai.py) — direct import
  - `test_closing_the_sheet_leaves_the_book_readable_and_its_questions_waiting`
- [tests/test_ux_phase1_finish.py](../../../../../tests/test_ux_phase1_finish.py) — direct import
- [tests/test_ux_phase1_landing.py](../../../../../tests/test_ux_phase1_landing.py) — direct import
  - `test_todays_plan_reads_mains_exam_predicate_for_the_reading_step`
- [tests/test_ux_phase1_review_fixes.py](../../../../../tests/test_ux_phase1_review_fixes.py) — direct import
  - `test_f11_retry_tries_the_zero_model_repair_first_then_a_fresh_run`
  - `test_f1_sending_a_whole_recording_out_waits_for_its_own_ok`
  - `test_f9_text_recognition_names_an_extractor_that_recognises_text`
  - `test_f9_text_recognition_without_an_extractor_that_can_do_it_says_so`
- [tests/test_ux_phase1_round2_rereview.py](../../../../../tests/test_ux_phase1_round2_rereview.py) — direct import
- [tests/test_ux_phase1_round2_review.py](../../../../../tests/test_ux_phase1_round2_review.py) — direct import
  - `test_f2_todays_plan_follows_the_switch`
- [tests/test_ux_phase1_usability_round1.py](../../../../../tests/test_ux_phase1_usability_round1.py) — direct import
  - `test_u10_the_practised_subject_comes_before_a_new_books_subject`
- [tests/test_ux_phase1_usability_round2.py](../../../../../tests/test_ux_phase1_usability_round2.py) — direct import
  - `test_r4_asking_for_text_recognition_that_is_not_installed_says_how_to_get_it`
- [tests/test_ux_phase2_shell.py](../../../../../tests/test_ux_phase2_shell.py) — direct import
  - `test_classic_keeps_the_old_shell_and_leaves_phase_4_alone`
  - `test_the_shell_switch_defaults_to_simple_and_reaches_the_app`
- [tests/test_ux_phase4_feedback.py](../../../../../tests/test_ux_phase4_feedback.py) — direct import
  - `test_f1l_the_scheduler_never_commits_or_serves_a_covered_probe`
  - `test_the_practice_feedback_switch_defaults_to_simple_and_reaches_the_app`
- [tests/test_ux_phase4_landing.py](../../../../../tests/test_ux_phase4_landing.py) — direct import
- [tests/test_vault_watcher_refresh.py](../../../../../tests/test_vault_watcher_refresh.py) — direct import
  - `test_non_item_watch_refresh_returns_the_updated_application_snapshot`
  - `test_practice_item_deletion_deactivates_cached_serving_state`
  - `test_practice_item_watch_refresh_is_incremental`
  - `test_watch_refresh_rejects_an_event_from_the_previously_selected_vault`
- [tests/test_voi_merge_composition.py](../../../../../tests/test_voi_merge_composition.py) — direct import
- [tests/test_voi_stopping.py](../../../../../tests/test_voi_stopping.py) — direct import
  - `test_the_continue_decision_rides_on_the_committed_presentation_and_the_offer`
  - `test_with_the_switches_off_the_offer_logs_no_value_decisions`
- [tests/test_waiting_room_offers_planned_drills_without_stems.py](../../../../../tests/test_waiting_room_offers_planned_drills_without_stems.py) — direct import
- [tests/test_wb3_path_and_km.py](../../../../../tests/test_wb3_path_and_km.py) — direct import
- [tests/test_wb3_source_flow.py](../../../../../tests/test_wb3_source_flow.py) — direct import
  - `test_sidecar_source_flow_handlers_end_to_end`
- [tests/test_why_reader.py](../../../../../tests/test_why_reader.py) — direct import
  - `test_why_get_returns_ids_numbers_and_codes_and_never_a_payload`
  - `test_why_get_withholds_an_items_reasons_and_says_where`
- [tests/test_writer_fence_recovery.py](../../../../../tests/test_writer_fence_recovery.py) — direct import
  - `test_a_load_refuses_a_config_behind_its_database_before_it_writes`
  - `test_a_refusal_raised_while_answering_another_failure_is_still_answered`
- [tests/test_writer_fence_scopes.py](../../../../../tests/test_writer_fence_scopes.py) — direct import
  - `test_a_sidecar_request_writes_under_its_own_contexts_vault`
- [tests/ux_phase1_add_source_helpers.py](../../../../../tests/ux_phase1_add_source_helpers.py) — direct import
- [tests/ux_phase4_feedback_helpers.py](../../../../../tests/ux_phase4_feedback_helpers.py) — direct import
- [tests/workbench_help_fakes.py](../../../../../tests/workbench_help_fakes.py) — direct import

## Modification guidance

- Change request/response adaptation or presentation here. Put reusable learning policy in its domain package, not in the adapter.
- Run the directly importing tests below, then the architecture/import-linter checks when imports or public ownership change.

### Regeneration and review checklist

1. Modify [src/learnloop_sidecar/context.py](../../../../../src/learnloop_sidecar/context.py) and its owning tests.
2. Regenerate [[Module Catalog]] so imports, symbols, source provenance, and test anchors remain current.
3. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_validate.py`.
4. If ownership or workflow behavior changed, update the linked canonical concept or workflow note—not a duplicate explanation here.
