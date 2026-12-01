---
title: "learnloop.ops.settings_store"
type: "module-reference"
status: "current"
refactor_status: "ACTIVE"
version: "1.0.0"
source_path: "src/learnloop/ops/settings_store.py"
source_paths:
  - "src/learnloop/ops/settings_store.py"
generated: true
generated_at: "2026-11-02"
package: "learnloop.ops"
layer: "domain"
concepts:
  - "State and Persistence"
  - "Configuration"
workflows:
  - "Configure AI Providers"
aliases:
  - "learnloop.ops.settings_store module"
  - "src/learnloop/ops/settings_store.py"
tags:
  - "docs/module"
  - "architecture/reference"
  - "refactor/active"
  - "layer/domain"
  - "package/learnloop-ops"
---

# `learnloop.ops.settings_store`

> [!info] Generated source reference
> Facts in this note are generated from the Python AST and repository tests, at the commit in [[Reference/_generated|Generated Reference Provenance]]. Purpose and change guidance are conservative inferences from those facts. Regenerate with `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_generate.py`; do not hand-edit generated sections.

Up: [[Reference/Modules/learnloop/ops/_package|learnloop.ops]] · Root: [[Module Catalog]] · Jump to [[#Public API|API]], [[#Who imports or calls it|callers]], [[#Tests that define behavior|tests]], or [[#Modification guidance|change guidance]].

## Why this module exists

`learnloop.ops.settings_store` exists within [[Reference/Modules/learnloop/ops/_package|learnloop.ops]] to own the behavior summarized by its module contract: Persistence for the Settings tab.

The authoritative system-level explanation remains in [[State and Persistence]], [[Configuration]]; this note records where this source module participates rather than restating those concepts.

^module-purpose

## Source facts

| Fact | Value |
|---|---|
| Source | [src/learnloop/ops/settings_store.py](../../../../../../src/learnloop/ops/settings_store.py) |
| Source lines | 274 |
| Owning package | [[Reference/Modules/learnloop/ops/_package|learnloop.ops]] |
| Architecture layer | `domain` |
| Refactor status | `ACTIVE` |

## Public API

- `class SettingsStoreError(ValueError)` ([source](../../../../../../src/learnloop/ops/settings_store.py), line 30)
  - `__init__(self, code: str, message: str)` (line 31; internal)
- `openrouter_profile_name(use_case: str) -> str` ([source](../../../../../../src/learnloop/ops/settings_store.py), line 50)
- `openrouter_task_profile_values(base: AIProviderConfig, model: str, *, input_modalities: list[str] | None=None) -> dict[str, Any]` ([source](../../../../../../src/learnloop/ops/settings_store.py), line 54) — Concrete keys for a per-use-case OpenRouter profile cloned from ``base``.
- `apply_config_updates(config_path: Path, updates: Mapping[tuple[str, ...], Any]) -> None` ([source](../../../../../../src/learnloop/ops/settings_store.py), line 87) — Set dotted key-paths in ``learnloop.toml``, preserving comments/layout.
- `updated_config_text(text: str, updates: Mapping[tuple[str, ...], Any], *, source: Path | str='config') -> str` ([source](../../../../../../src/learnloop/ops/settings_store.py), line 104) — ``text`` (a ``learnloop.toml``) with each dotted key-path set, every comment and the layout kept.
- `copy_ai_settings(source_path: Path, target_path: Path) -> bool` ([source](../../../../../../src/learnloop/ops/settings_store.py), line 139) — Copy the persisted ``[ai]`` provider selection from one vault's ``learnloop.toml`` into another's.
- `save_ai_settings_to(source_path: Path, target_path: Path) -> bool` ([source](../../../../../../src/learnloop/ops/settings_store.py), line 202) — Mirror a vault's ``[ai]`` selection into ``target_path``, creating the target (and its parent dir) if absent.
- `upsert_env_var(path: Path, key: str, value: str | None) -> None` ([source](../../../../../../src/learnloop/ops/settings_store.py), line 226) — Set (or remove, when ``value`` is None) ``KEY=value`` in a dotenv file.

### Module constants

- `USE_CASE_ROUTES` ([src/learnloop/ops/settings_store.py](../../../../../../src/learnloop/ops/settings_store.py), line 38)

## Internal implementation anchors

- `_flatten_into_updates(prefix: tuple[str, ...], table: Mapping[str, Any], updates: dict[tuple[str, ...], Any]) -> None` ([source](../../../../../../src/learnloop/ops/settings_store.py), line 216)

## Who imports or calls it

> [!note] Static evidence boundary
> “Calls” below means a direct call through a statically imported name that the AST can resolve. Registry, entry-point, reflection, and string-based dispatch can add runtime consumers.

- [[Reference/Modules/learnloop/bootstrap|learnloop.bootstrap]] — imports `SettingsStoreError`, `copy_ai_settings`; statically calls `copy_ai_settings`
- [[Reference/Modules/learnloop/ops/plan_transport|learnloop.ops.plan_transport]] — imports `apply_config_updates`; statically calls `apply_config_updates`
- [[Reference/Modules/learnloop/ops/upgrades|learnloop.ops.upgrades]] — imports `updated_config_text`; statically calls `updated_config_text`
- [[Reference/Modules/learnloop_sidecar/handlers/correspondents|learnloop_sidecar.handlers.correspondents]] — imports `SettingsStoreError`, `apply_config_updates`; statically calls `SettingsStoreError`, `apply_config_updates`
- [[Reference/Modules/learnloop_sidecar/handlers/figures|learnloop_sidecar.handlers.figures]] — imports `SettingsStoreError`, `apply_config_updates`; statically calls `apply_config_updates`
- [[Reference/Modules/learnloop_sidecar/handlers/first_run|learnloop_sidecar.handlers.first_run]] — imports `SettingsStoreError`, `USE_CASE_ROUTES`, `apply_config_updates`, `save_ai_settings_to`; statically calls `apply_config_updates`, `save_ai_settings_to`
- [[Reference/Modules/learnloop_sidecar/handlers/hints|learnloop_sidecar.handlers.hints]] — imports `SettingsStoreError`, `apply_config_updates`; statically calls `apply_config_updates`
- [[Reference/Modules/learnloop_sidecar/handlers/notes|learnloop_sidecar.handlers.notes]] — imports `SettingsStoreError`, `apply_config_updates`; statically calls `apply_config_updates`
- [[Reference/Modules/learnloop_sidecar/handlers/reader|learnloop_sidecar.handlers.reader]] — imports `SettingsStoreError`, `apply_config_updates`; statically calls `apply_config_updates`
- [[Reference/Modules/learnloop_sidecar/handlers/settings|learnloop_sidecar.handlers.settings]] — imports `SettingsStoreError`, `USE_CASE_ROUTES`, `apply_config_updates`, `openrouter_profile_name`, `openrouter_task_profile_values`, `save_ai_settings_to`, `upsert_env_var`; statically calls `apply_config_updates`, `openrouter_profile_name`, `openrouter_task_profile_values`, `save_ai_settings_to`, `upsert_env_var`

### Repository tooling consumers

- [scripts/ux_walk/bridge.py](../../../../../../scripts/ux_walk/bridge.py); calls `apply_config_updates`
- [scripts/ux_walk/phone_proxy.py](../../../../../../scripts/ux_walk/phone_proxy.py); calls `apply_config_updates`

## Dependencies

### LearnLoop dependencies

- [[Reference/Modules/learnloop/config/__init__|learnloop.config]] — imports `AIProviderConfig`, `CODEX_PROVIDER_NAMES`, `ENV_KEY_RE`

### Platform and third-party dependencies

- Standard library: `__future__`, `collections`, `os`, `pathlib`, `tomllib`, `typing`
- Third party: `tomlkit`

## Larger workflow participation

Use this module in context through:

- [[Configure AI Providers]]

Static participation evidence comes from [[Reference/Modules/learnloop/bootstrap|learnloop.bootstrap]], [[Reference/Modules/learnloop/ops/plan_transport|learnloop.ops.plan_transport]], [[Reference/Modules/learnloop/ops/upgrades|learnloop.ops.upgrades]], [[Reference/Modules/learnloop_sidecar/handlers/correspondents|learnloop_sidecar.handlers.correspondents]], [[Reference/Modules/learnloop_sidecar/handlers/figures|learnloop_sidecar.handlers.figures]] and 5 more.

The workflow notes own end-to-end sequencing; this reference owns only the module-level source map, contracts, and change surface.

## Tests that define behavior

- [tests/helpers.py](../../../../../../tests/helpers.py) — direct import
- [tests/ink_helpers.py](../../../../../../tests/ink_helpers.py) — direct import
- [tests/protection_matrix_helpers.py](../../../../../../tests/protection_matrix_helpers.py) — direct import
- [tests/protection_remaining_helpers.py](../../../../../../tests/protection_remaining_helpers.py) — direct import
- [tests/rich_fixtures.py](../../../../../../tests/rich_fixtures.py) — direct import
- [tests/test_concept_animation_service.py](../../../../../../tests/test_concept_animation_service.py) — direct import
  - `test_request_video_model_requires_a_ready_route`
  - `test_storyboard_total_is_checked_on_the_clamped_durations`
- [tests/test_figure_rich_job_golden.py](../../../../../../tests/test_figure_rich_job_golden.py) — direct import
- [tests/test_followups_batch7_prefetch_capped_resume.py](../../../../../../tests/test_followups_batch7_prefetch_capped_resume.py) — direct import
- [tests/test_ingest_eligibility_contract.py](../../../../../../tests/test_ingest_eligibility_contract.py) — direct import
  - `test_page_ranges_are_refused_under_exactly_the_engines_settings_name`
- [tests/test_ingest_runner.py](../../../../../../tests/test_ingest_runner.py) — direct import
  - `test_audio_transcription_mode_uses_endpoint_without_native_route`
  - `test_default_synthesis_client_resolves_openrouter_in_inherited_new_vault`
  - `test_explicit_transcription_route_uses_named_profile_without_legacy_switch`
  - `test_native_audio_unready_falls_back_when_opted_in`
  - `test_native_pdf_fallback_when_unavailable_uses_local_with_health_flag`
  - `test_native_pdf_rejects_oversized_file`
  - `test_native_route_takes_precedence_over_openrouter_transcription_setting`
  - `test_routed_transcription_keeps_the_chat_upload_size_cap`
  - `test_transcription_route_never_falls_back_to_an_unconsented_provider`
- [tests/test_notes_as_learner_text.py](../../../../../../tests/test_notes_as_learner_text.py) — direct import
  - `test_a_vault_opened_with_the_opt_in_on_queues_its_linked_notes`
  - `test_f3_revoking_consent_before_dispatch_sends_nothing`
  - `test_f3_switched_off_before_the_final_write_writes_nothing`
- [tests/test_one_ai_ok.py](../../../../../../tests/test_one_ai_ok.py) — direct import
  - `test_the_ok_is_read_live_from_the_library_and_from_this_computer`
- [tests/test_protection_surface_matrix.py](../../../../../../tests/test_protection_surface_matrix.py) — direct import
- [tests/test_reader_ink_glm_ocr.py](../../../../../../tests/test_reader_ink_glm_ocr.py) — direct import
  - `test_a_local_backend_that_does_not_answer_is_not_available`
  - `test_one_admission_and_receipt_at_ingests_price_and_a_retry_spends_nothing`
- [tests/test_settings_sidecar.py](../../../../../../tests/test_settings_sidecar.py) — direct import
  - `test_detect_provider_capabilities_without_a_model_skips_the_network`
  - `test_start_import_batch_fails_fast_for_native_pdf_conflicts`
  - `test_update_provider_modalities_materializes_a_compat_derived_profile`
- [tests/test_settings_store.py](../../../../../../tests/test_settings_store.py) — direct import
  - `test_apply_config_updates_creates_missing_tables`
  - `test_apply_config_updates_is_atomic_on_parse_failure`
  - `test_apply_config_updates_missing_file`
  - `test_apply_config_updates_preserves_comments_and_unrelated_lines`
  - `test_copy_ai_settings_copies_routing_and_materialized_profiles`
  - `test_copy_ai_settings_default_source_is_semantic_noop`
  - `test_copy_ai_settings_errors_on_missing_or_invalid_source`
  - `test_openrouter_task_profile_values_prefers_explicit_modalities`
  - `test_openrouter_task_profile_values_round_trip`
  - `test_save_ai_settings_to_creates_target_and_seeds_new_vault`
  - `test_upsert_env_var_appends_and_replaces_preserving_other_lines`
  - `test_upsert_env_var_rejects_bad_names_and_newlines`
  - `test_upsert_env_var_removes_key_on_none_and_creates_parents`
- [tests/test_sidecar_animation.py](../../../../../../tests/test_sidecar_animation.py) — direct import
- [tests/test_sidecar_contract.py](../../../../../../tests/test_sidecar_contract.py) — direct import
  - `test_update_ingest_settings_transcription_provider_switch`
- [tests/test_ux_walk_harness.py](../../../../../../tests/test_ux_walk_harness.py) — direct import
  - `test_the_perplexity_decider_is_written_and_its_routes_classified`
- [tests/ux_phase1_support.py](../../../../../../tests/ux_phase1_support.py) — direct import

## Modification guidance

- Make changes here when the responsibility remains settings store within learnloop.ops; otherwise move the behavior to its owning boundary.
- Run the directly importing tests below, then the architecture/import-linter checks when imports or public ownership change.

### Regeneration and review checklist

1. Modify [src/learnloop/ops/settings_store.py](../../../../../../src/learnloop/ops/settings_store.py) and its owning tests.
2. Regenerate [[Module Catalog]] so imports, symbols, source provenance, and test anchors remain current.
3. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_validate.py`.
4. If ownership or workflow behavior changed, update the linked canonical concept or workflow note—not a duplicate explanation here.
