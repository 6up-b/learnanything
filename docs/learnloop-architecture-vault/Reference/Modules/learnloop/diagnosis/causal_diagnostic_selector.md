---
title: "learnloop.diagnosis.causal_diagnostic_selector"
type: "module-reference"
status: "current"
refactor_status: "EVALUATION"
version: "1.0.0"
source_path: "src/learnloop/diagnosis/causal_diagnostic_selector.py"
source_paths:
  - "src/learnloop/diagnosis/causal_diagnostic_selector.py"
generated: true
generated_at: "2026-11-02"
package: "learnloop.diagnosis"
layer: "domain"
concepts:
  - "Learning System"
workflows:
  - "Process Model Output"
aliases:
  - "learnloop.diagnosis.causal_diagnostic_selector module"
  - "src/learnloop/diagnosis/causal_diagnostic_selector.py"
tags:
  - "docs/module"
  - "architecture/reference"
  - "refactor/evaluation"
  - "layer/domain"
  - "package/learnloop-diagnosis"
---

# `learnloop.diagnosis.causal_diagnostic_selector`

> [!info] Generated source reference
> Facts in this note are generated from the Python AST and repository tests, at the commit in [[Reference/_generated|Generated Reference Provenance]]. Purpose and change guidance are conservative inferences from those facts. Regenerate with `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_generate.py`; do not hand-edit generated sections.

Up: [[Reference/Modules/learnloop/diagnosis/_package|learnloop.diagnosis]] · Root: [[Module Catalog]] · Jump to [[#Public API|API]], [[#Who imports or calls it|callers]], [[#Tests that define behavior|tests]], or [[#Modification guidance|change guidance]].

## Why this module exists

`learnloop.diagnosis.causal_diagnostic_selector` exists within [[Reference/Modules/learnloop/diagnosis/_package|learnloop.diagnosis]] to own the behavior summarized by its module contract: Causal loss tables and likelihood regimes for instructional valuation.

The authoritative system-level explanation remains in [[Learning System]]; this note records where this source module participates rather than restating those concepts.

^module-purpose

## Source facts

| Fact | Value |
|---|---|
| Source | [src/learnloop/diagnosis/causal_diagnostic_selector.py](../../../../../../src/learnloop/diagnosis/causal_diagnostic_selector.py) |
| Source lines | 213 |
| Owning package | [[Reference/Modules/learnloop/diagnosis/_package|learnloop.diagnosis]] |
| Architecture layer | `domain` |
| Refactor status | `EVALUATION` |

> [!note] Evaluation-only authority
> This module computes shadow, audit, or offline evidence. Its outputs do not directly choose learner-facing actions unless a governed promotion path says otherwise.

## Public API

- `duration_estimates_for_repair_classes(repository: Repository, repair_class_ids: Sequence[str]) -> dict[str, dict[str, Any]]` ([source](../../../../../../src/learnloop/diagnosis/causal_diagnostic_selector.py), line 31) — Minutes per repair class with an honest source label.
- `build_causal_loss_table(repository: Repository, *, repair_class_by_hypothesis: Mapping[str, str | None], duration_overrides: Mapping[str, float] | None=None, unresolved_minutes: Mapping[str, Mapping[str, Any]] | None=None) -> tuple[AL.LossTable | None, dict[str, Any]]` ([source](../../../../../../src/learnloop/diagnosis/causal_diagnostic_selector.py), line 73) — L(hypothesis, repair_class) for the factor's concrete hypotheses.
- `likelihood_regime_for_candidate(repository: Repository, candidate: Mapping[str, Any] | None, *, concrete_hypothesis_ids: Sequence[str]) -> tuple[str, dict[str, Any], dict[str, dict[str, float]] | None]` ([source](../../../../../../src/learnloop/diagnosis/causal_diagnostic_selector.py), line 137) — Classify the likelihood arm and, for arm B, build the noiseless member.

### Module constants

- `LOSS_TABLE_REGIME_SHADOW_V1` ([src/learnloop/diagnosis/causal_diagnostic_selector.py](../../../../../../src/learnloop/diagnosis/causal_diagnostic_selector.py), line 22)
- `LOSS_TABLE_REGIME_MEASURED_V1` ([src/learnloop/diagnosis/causal_diagnostic_selector.py](../../../../../../src/learnloop/diagnosis/causal_diagnostic_selector.py), line 23)

## Internal implementation anchors

- `_stable_emission_key(values: Mapping[str, Any]) -> str` ([source](../../../../../../src/learnloop/diagnosis/causal_diagnostic_selector.py), line 26)

## Who imports or calls it

> [!note] Static evidence boundary
> “Calls” below means a direct call through a statically imported name that the AST can resolve. Registry, entry-point, reflection, and string-based dispatch can add runtime consumers.

- [[Reference/Modules/learnloop/daily_plan/learner_probe|learnloop.daily_plan.learner_probe]] — imports `duration_estimates_for_repair_classes`; statically calls `duration_estimates_for_repair_classes`
- [[Reference/Modules/learnloop/instructional/valuation|learnloop.instructional.valuation]] — imports `build_causal_loss_table`, `likelihood_regime_for_candidate`; statically calls `build_causal_loss_table`, `likelihood_regime_for_candidate`

## Dependencies

### LearnLoop dependencies

- [[Reference/Modules/learnloop/db/repositories|learnloop.db.repositories]] — imports `Repository`
- [[Reference/Modules/learnloop/diagnosis/causal_probe_coherence|learnloop.diagnosis.causal_probe_coherence]] — imports `BLIND_INPUT_CONTRACT_VERSION`, `bundle_feature_row_report`; calls `bundle_feature_row_report`
- [[Reference/Modules/learnloop/scheduling/action_loss|learnloop.scheduling.action_loss]] — imports `module`; calls `build_loss_table`

### Platform and third-party dependencies

- Standard library: `__future__`, `hashlib`, `json`, `typing`
- Third party: none imported directly

## Larger workflow participation

Use this module in context through:

- [[Process Model Output]]

Static participation evidence comes from [[Reference/Modules/learnloop/daily_plan/learner_probe|learnloop.daily_plan.learner_probe]], [[Reference/Modules/learnloop/instructional/valuation|learnloop.instructional.valuation]].

The workflow notes own end-to-end sequencing; this reference owns only the module-level source map, contracts, and change surface.

## Tests that define behavior

- [tests/diagnosis_identity_helpers.py](../../../../../../tests/diagnosis_identity_helpers.py) — direct import
- [tests/test_causal_shadow_selection.py](../../../../../../tests/test_causal_shadow_selection.py) — direct import
  - `test_duration_estimates_carry_honest_provenance`
  - `test_no_action_mapping_is_a_typed_abstention_not_a_fabricated_route`
  - `test_stripping_the_h_other_disposition_demotes_arm_b`
- [tests/test_probe_router_decision_integrity.py](../../../../../../tests/test_probe_router_decision_integrity.py) — direct import
  - `test_r16_each_repair_is_priced_at_its_own_minutes`

## Modification guidance

- Change causal diagnostic selector policy here when diagnosis owns the invariant; expose cross-domain use through public names and avoid new private or function-local dependency edges.
- Keep this module's shadow/offline outputs decision-inert. Promotion into live policy requires the governed evidence and cutover path documented by its source contract.
- Run the directly importing tests below, then the architecture/import-linter checks when imports or public ownership change.

### Regeneration and review checklist

1. Modify [src/learnloop/diagnosis/causal_diagnostic_selector.py](../../../../../../src/learnloop/diagnosis/causal_diagnostic_selector.py) and its owning tests.
2. Regenerate [[Module Catalog]] so imports, symbols, source provenance, and test anchors remain current.
3. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_validate.py`.
4. If ownership or workflow behavior changed, update the linked canonical concept or workflow note—not a duplicate explanation here.
