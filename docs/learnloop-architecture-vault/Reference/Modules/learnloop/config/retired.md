---
title: "learnloop.config.retired"
type: "module-reference"
status: "current"
refactor_status: "ACTIVE"
version: "1.0.0"
source_path: "src/learnloop/config/retired.py"
source_paths:
  - "src/learnloop/config/retired.py"
generated: true
generated_at: "2026-11-02"
package: "learnloop.config"
layer: "infrastructure"
concepts:
  - "Configuration"
  - "Architecture Overview"
workflows:
  - "Initialize a Vault"
aliases:
  - "learnloop.config.retired module"
  - "src/learnloop/config/retired.py"
tags:
  - "docs/module"
  - "architecture/reference"
  - "refactor/active"
  - "layer/infrastructure"
  - "package/learnloop-config"
---

# `learnloop.config.retired`

> [!info] Generated source reference
> Facts in this note are generated from the Python AST and repository tests, at the commit in [[Reference/_generated|Generated Reference Provenance]]. Purpose and change guidance are conservative inferences from those facts. Regenerate with `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_generate.py`; do not hand-edit generated sections.

Up: [[Reference/Modules/learnloop/config/_package|learnloop.config]] · Root: [[Module Catalog]] · Jump to [[#Public API|API]], [[#Who imports or calls it|callers]], [[#Tests that define behavior|tests]], or [[#Modification guidance|change guidance]].

## Why this module exists

`learnloop.config.retired` exists within [[Reference/Modules/learnloop/config/_package|learnloop.config]] to own the behavior summarized by its module contract: Config fields that were removed (fields nothing read, and the kill switches the version floor passed), kept only for the identities that hashed them.

The authoritative system-level explanation remains in [[Configuration]], [[Architecture Overview]]; this note records where this source module participates rather than restating those concepts.

^module-purpose

## Source facts

| Fact | Value |
|---|---|
| Source | [src/learnloop/config/retired.py](../../../../../../src/learnloop/config/retired.py) |
| Source lines | 320 |
| Owning package | [[Reference/Modules/learnloop/config/_package|learnloop.config]] |
| Architecture layer | `infrastructure` |
| Refactor status | `ACTIVE` |

## Public API

- `class RetiredField` ([source](../../../../../../src/learnloop/config/retired.py), line 32) — A removed field: the model class it lived on, its path there (two names for a leaf of a removed section), its type and default there, and the label of the refactor step that removed it (data).
- `class KeepsRetiredFields(BaseModel)` ([source](../../../../../../src/learnloop/config/retired.py), line 172) — A config model some of whose fields arc C retired (:data:`RETIRED_FIELDS`).
  - `_remember_retired_values(cls, data: Any, handler: Any) -> Any` (line 183; internal)
- `remembering(model: _Model, **values: Any) -> _Model` ([source](../../../../../../src/learnloop/config/retired.py), line 206) — ``model``, remembering ``values`` for its retired fields as if its input had set them: a built-in default that set one at construction before the removal (the ``recall_failure`` impact's ``lo_mastery_delta``).
- `carry_retired_values(source: BaseModel, target: BaseModel, *, replaced: tuple[tuple[str, ...], ...]=()) -> None` ([source](../../../../../../src/learnloop/config/retired.py), line 217) — Give every model under ``target`` the retired values its counterpart under ``source`` remembers.
- `retired_value(model: BaseModel, name: str) -> Any` ([source](../../../../../../src/learnloop/config/retired.py), line 247) — A retired field's value as the model's input gave it (else its recorded default), for a predecessor tag's rule that still reads it below the tag that retired it: ``probe.block.family_redundancy_penalty`` below mvp-0.77 (the only such field).
- `identity_dump(model: BaseModel) -> dict[str, Any]` ([source](../../../../../../src/learnloop/config/retired.py), line 258) — ``model.model_dump(mode="json")`` with every retired field under it put back, for a hash that is compared.
- `identity_view(model: BaseModel, fields: tuple[str, ...]) -> dict[str, Any]` ([source](../../../../../../src/learnloop/config/retired.py), line 270) — The named ``fields`` of :func:`identity_dump`: an explicit identity view of a flat config section.

### Module constants

- `RETIRED_FIELDS` ([src/learnloop/config/retired.py](../../../../../../src/learnloop/config/retired.py), line 52)
- `_BY_MODEL` ([src/learnloop/config/retired.py](../../../../../../src/learnloop/config/retired.py), line 139)
- `_MISSING` ([src/learnloop/config/retired.py](../../../../../../src/learnloop/config/retired.py), line 143)

### Explicit exports

`__all__` declares:

- `RETIRED_FIELDS`
- `KeepsRetiredFields`
- `RetiredField`
- `carry_retired_values`
- `identity_dump`
- `identity_view`
- `remembering`
- `retired_value`

## Internal implementation anchors

- `_adapter(annotation: Any) -> TypeAdapter[Any]` ([source](../../../../../../src/learnloop/config/retired.py), line 148)
- `_coerce(field: RetiredField, raw: Any) -> Any` ([source](../../../../../../src/learnloop/config/retired.py), line 152) — ``raw`` as the removed field read it (lax pydantic validation of its old type), JSON-safe.
- `_given(data: Any, path: tuple[str, ...]) -> Any` ([source](../../../../../../src/learnloop/config/retired.py), line 164)
- `_without_retired_keys(cls: type[BaseModel], data: Any) -> Any` ([source](../../../../../../src/learnloop/config/retired.py), line 193) — ``data`` without this model's retired keys where the model refuses unknown keys (there a vault that still sets a retired key would no longer load), and without those marked ``drop_from_input``.
- `_carry(source: Any, target: Any, path: tuple[str, ...], replaced: tuple[tuple[str, ...], ...]) -> None` ([source](../../../../../../src/learnloop/config/retired.py), line 230)
- `_put_back(model: BaseModel, dump: dict[str, Any]) -> None` ([source](../../../../../../src/learnloop/config/retired.py), line 287)
- `_descend(value: Any, node: Any) -> None` ([source](../../../../../../src/learnloop/config/retired.py), line 307)

## Who imports or calls it

> [!note] Static evidence boundary
> “Calls” below means a direct call through a statically imported name that the AST can resolve. Registry, entry-point, reflection, and string-based dispatch can add runtime consumers.

- [[Reference/Modules/learnloop/cli/field|learnloop.cli.field]] — imports `identity_dump`; statically calls `identity_dump`
- [[Reference/Modules/learnloop/cli/success_head|learnloop.cli.success_head]] — imports `identity_dump`; statically calls `identity_dump`
- [[Reference/Modules/learnloop/config/schema|learnloop.config.schema]] — imports `KeepsRetiredFields`, `remembering`; statically calls `remembering`
- [[Reference/Modules/learnloop/content/facet_identity/judge|learnloop.content.facet_identity.judge]] — imports `identity_view`; statically calls `identity_view`
- [[Reference/Modules/learnloop/content/synthesis/graph_nomination|learnloop.content.synthesis.graph_nomination]] — imports `identity_view`; statically calls `identity_view`
- [[Reference/Modules/learnloop/diagnosis/probe_episodes|learnloop.diagnosis.probe_episodes]] — imports `retired_value`; statically calls `retired_value`
- [[Reference/Modules/learnloop/diagnosis/voi_forecasting|learnloop.diagnosis.voi_forecasting]] — imports `retired_value`; statically calls `retired_value`
- [[Reference/Modules/learnloop/field/predictors|learnloop.field.predictors]] — imports `identity_dump`; statically calls `identity_dump`
- [[Reference/Modules/learnloop/ops/embedding_compare|learnloop.ops.embedding_compare]] — imports `identity_dump`; statically calls `identity_dump`
- [[Reference/Modules/learnloop/placement/predictor|learnloop.placement.predictor]] — imports `identity_dump`; statically calls `identity_dump`
- [[Reference/Modules/learnloop/substrate/shadow_rebuild|learnloop.substrate.shadow_rebuild]] — imports `carry_retired_values`; statically calls `carry_retired_values`

## Dependencies

### LearnLoop dependencies

No internal Python dependency was found by static analysis.

### Platform and third-party dependencies

- Standard library: `__future__`, `collections`, `dataclasses`, `functools`, `typing`
- Third party: `pydantic`

## Larger workflow participation

Use this module in context through:

- [[Initialize a Vault]]

Static participation evidence comes from [[Reference/Modules/learnloop/cli/field|learnloop.cli.field]], [[Reference/Modules/learnloop/cli/success_head|learnloop.cli.success_head]], [[Reference/Modules/learnloop/config/schema|learnloop.config.schema]], [[Reference/Modules/learnloop/content/facet_identity/judge|learnloop.content.facet_identity.judge]], [[Reference/Modules/learnloop/content/synthesis/graph_nomination|learnloop.content.synthesis.graph_nomination]] and 6 more.

The workflow notes own end-to-end sequencing; this reference owns only the module-level source map, contracts, and change surface.

## Tests that define behavior

- [tests/identity_pins_helpers.py](../../../../../../tests/identity_pins_helpers.py) — direct import
- [tests/test_first_questions_arrive.py](../../../../../../tests/test_first_questions_arrive.py) — direct import
  - `test_the_ceiling_at_its_default_leaves_every_whole_config_hash_as_it_was`
- [tests/test_identity_pins.py](../../../../../../tests/test_identity_pins.py) — direct import
  - `test_an_identity_view_leaves_out_an_added_field_and_refuses_a_removed_one`
- [tests/test_probe_policy.py](../../../../../../tests/test_probe_policy.py) — direct import
  - `test_family_redundancy_penalty_after_observation_below_mvp_077`
- [tests/test_reader_ink_glm_ocr.py](../../../../../../tests/test_reader_ink_glm_ocr.py) — direct import
  - `test_the_retired_vision_route_keeps_whole_config_bytes`
- [tests/test_retired_config_identities.py](../../../../../../tests/test_retired_config_identities.py) — direct import
  - `test_a_config_setting_the_removed_switches_keeps_every_identity`
  - `test_a_config_setting_the_retired_figure_switches_keeps_every_identity`
  - `test_a_config_setting_todays_removed_switches_keeps_every_identity`
  - `test_a_shadow_candidate_built_without_assignments_keeps_every_retired_value`
  - `test_a_vault_that_still_sets_a_removed_switch_loads_and_the_switch_reads_nothing`
  - `test_a_vault_that_still_sets_a_retired_figure_switch_loads_and_the_switch_reads_nothing`
  - `test_retired_fields_stay_off_the_models_and_out_of_every_other_dump`
  - `test_the_config_identity_reproduces_both_recorded_digests`
  - `test_the_difficulty_labels_retired_config_still_loads_and_only_an_identity_dump_shows_it`
  - `test_the_lesson_suggestions_section_still_refuses_an_unknown_key_but_loads_its_retired_ones`
- [tests/test_vault_report.py](../../../../../../tests/test_vault_report.py) — direct import
  - `test_the_floor_tables_match_the_schema_and_the_switch_table`

## Modification guidance

- Change configuration behavior in the schema, loader, compatibility normalizer, or template owner that matches the concern; preserve one-way legacy normalization.
- Run the directly importing tests below, then the architecture/import-linter checks when imports or public ownership change.
- Treat `__all__` as an intentional compatibility surface and update consumers and documentation when it changes.

### Regeneration and review checklist

1. Modify [src/learnloop/config/retired.py](../../../../../../src/learnloop/config/retired.py) and its owning tests.
2. Regenerate [[Module Catalog]] so imports, symbols, source provenance, and test anchors remain current.
3. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_validate.py`.
4. If ownership or workflow behavior changed, update the linked canonical concept or workflow note—not a duplicate explanation here.
