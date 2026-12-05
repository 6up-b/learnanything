---
title: "learnloop.followup_run.admission"
type: "module-reference"
status: "current"
refactor_status: "ACTIVE"
version: "1.0.0"
source_path: "src/learnloop/followup_run/admission.py"
source_paths:
  - "src/learnloop/followup_run/admission.py"
generated: true
generated_at: "2026-11-02"
package: "learnloop.followup_run"
layer: "domain"
concepts:
  - "Architecture Overview"
workflows:
  - "Initialize a Vault"
  - "Start a Learning Cycle"
aliases:
  - "learnloop.followup_run.admission module"
  - "src/learnloop/followup_run/admission.py"
tags:
  - "docs/module"
  - "architecture/reference"
  - "refactor/active"
  - "layer/domain"
  - "package/learnloop-followup-run"
---

# `learnloop.followup_run.admission`

> [!info] Generated source reference
> Facts in this note are generated from the Python AST and repository tests, at the commit in [[Reference/_generated|Generated Reference Provenance]]. Purpose and change guidance are conservative inferences from those facts. Regenerate with `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_generate.py`; do not hand-edit generated sections.

Up: [[Reference/Modules/learnloop/followup_run/_package|learnloop.followup_run]] · Root: [[Module Catalog]] · Jump to [[#Public API|API]], [[#Who imports or calls it|callers]], [[#Tests that define behavior|tests]], or [[#Modification guidance|change guidance]].

## Why this module exists

`learnloop.followup_run.admission` exists within [[Reference/Modules/learnloop/followup_run/_package|learnloop.followup_run]] to own the behavior summarized by its module contract: From an authored question to a pinned offer, with no human in the loop (spec §4.1, §5.1).

The authoritative system-level explanation remains in [[Architecture Overview]]; this note records where this source module participates rather than restating those concepts.

^module-purpose

## Source facts

| Fact | Value |
|---|---|
| Source | [src/learnloop/followup_run/admission.py](../../../../../../src/learnloop/followup_run/admission.py) |
| Source lines | 499 |
| Owning package | [[Reference/Modules/learnloop/followup_run/_package|learnloop.followup_run]] |
| Architecture layer | `domain` |
| Refactor status | `ACTIVE` |

## Public API

- `class AdmissionFailed(RuntimeError)` ([source](../../../../../../src/learnloop/followup_run/admission.py), line 54) — No question passed the checks (§6.2).
  - `__init__(self, reason: str, *, detail: Mapping[str, Any] | None=None) -> None` (line 57; internal)
- `class OfferRefused(RuntimeError)` ([source](../../../../../../src/learnloop/followup_run/admission.py), line 63) — A hard refusal arrived at the pin (an episode conflict): nothing is served.
  - `__init__(self, reason: str) -> None` (line 66; internal)
- `class AdmittedProbe` ([source](../../../../../../src/learnloop/followup_run/admission.py), line 72)
- `blind_generator(probe: AuthoredProbe) -> Any` ([source](../../../../../../src/learnloop/followup_run/admission.py), line 82) — Bundles over the deterministic sensor's vocabulary, uniform across hypotheses.
- `manipulation_contract(probe: AuthoredProbe, *, system_axes: Iterable[str]=()) -> dict[str, Any]` ([source](../../../../../../src/learnloop/followup_run/admission.py), line 134)
- `author_probe(vault: Any, repository: Repository, *, workflow: Mapping[str, Any], factor_id: str, decision: Mapping[str, Any], client: Any, avoid_phrases: Sequence[str]=(), rejection_reason: str | None=None, retry_deadline: datetime | None=None, clock: Clock | None=None, contract_job: Any=None) -> tuple[AuthoredProbe, Any, Any]` ([source](../../../../../../src/learnloop/followup_run/admission.py), line 176) — The one authoring call for this workflow, and its output checks.
- `class GatedItem` ([source](../../../../../../src/learnloop/followup_run/admission.py), line 243) — An authored question that passed admission's checks, not written anywhere yet: the practice item it becomes, its family link (``Repository.link_probe_item_family``'s arguments) and its identity revision.
  - `id(self) -> str` (line 252; public)
- `gated_item(vault: Any, repository: Repository, probe: AuthoredProbe, *, template: Any, card: Any, workflow_id: str | None, episode_id: str | None=None, client: Any=None, clock: Clock | None=None, practice_mode: str='diagnostic_probe', attempt_types: Sequence[str]=('diagnostic_probe', 'dont_know')) -> GatedItem` ([source](../../../../../../src/learnloop/followup_run/admission.py), line 256) — The mint's payload and checks (§4.1), nothing written: reserved questions (a sealed delayed check's by its hashes), the structural instance gate, never-before-seen, and no repeat of a sealed delayed check's id, surface family or prompt (which no vault item holds until it is serv…
- `persist_item(vault: Any, repository: Repository, probe: AuthoredProbe, *, template: Any, card: Any, workflow_id: str | None, episode_id: str | None=None, source: str='workflow', client: Any=None, clock: Clock | None=None) -> str` ([source](../../../../../../src/learnloop/followup_run/admission.py), line 364) — The mint's persistence and single-use handling, reused (§4.1).
- `admit(repository: Repository, *, candidate_id: str, receipt: Mapping[str, Any], clock: Clock | None=None) -> None` ([source](../../../../../../src/learnloop/followup_run/admission.py), line 388) — The machine admission receipt: the ladder, walked by what actually checked it.
- `commission_only(vault: Any, repository: Repository, probe: AuthoredProbe, *, factor_id: str, practice_item_id: str, client: Any=None, clock: Clock | None=None) -> str` ([source](../../../../../../src/learnloop/followup_run/admission.py), line 400) — An entry or a failed lane's later generation: an active candidate, pinned by no one yet.
- `commission_and_pin(vault: Any, repository: Repository, probe: AuthoredProbe, *, workflow: Mapping[str, Any], factor_id: str, router_decision_id: str | None, practice_item_id: str, client: Any=None, clock: Clock | None=None) -> AdmittedProbe` ([source](../../../../../../src/learnloop/followup_run/admission.py), line 437) — Commissioning of the explicit item, machine admission, and the pinned offer.

### Module constants

- `MACHINE_REVIEWER` ([src/learnloop/followup_run/admission.py](../../../../../../src/learnloop/followup_run/admission.py), line 46)
- `SYSTEM_AXES` ([src/learnloop/followup_run/admission.py](../../../../../../src/learnloop/followup_run/admission.py), line 50)
- `OUTCOME_SCHEMA` ([src/learnloop/followup_run/admission.py](../../../../../../src/learnloop/followup_run/admission.py), line 51)

### Explicit exports

`__all__` declares:

- `AdmissionFailed`
- `AdmittedProbe`
- `MACHINE_REVIEWER`
- `OfferRefused`
- `admit`
- `author_probe`
- `blind_generator`
- `commission_and_pin`
- `commission_only`
- `GatedItem`
- `gated_item`
- `manipulation_contract`
- `persist_item`

## Internal implementation anchors

- `_task_feature_axes(vault: Any, repository: Repository, factor_id: str, practice_item_id: str) -> set[str]` ([source](../../../../../../src/learnloop/followup_run/admission.py), line 119) — Each task feature of the missed item or the new one is an axis of the audit's diff, and none is the author's to declare (``AUTHOR_AXES``).
- `_template_and_card(vault: Any, repository: Repository, learning_object_id: str, clock: Clock | None) -> tuple[Any, Any]` ([source](../../../../../../src/learnloop/followup_run/admission.py), line 145)
- `_restore_open_set_arm(repository: Repository, factor: Mapping[str, Any]) -> None` ([source](../../../../../../src/learnloop/followup_run/admission.py), line 159) — A factor written before the tag lost its ``H_OTHER`` arm when its episode was materialized a second time; every open factor on the owner's copies has.
- `_reserved(vault: Any, repository: Repository) -> Any` ([source](../../../../../../src/learnloop/followup_run/admission.py), line 233)
- `_sealed_repeats(repository: Repository, payload: Mapping[str, Any]) -> list[str]` ([source](../../../../../../src/learnloop/followup_run/admission.py), line 342) — The instance gate's duplication rule against the questions sealed for delayed checks on the same LO (teacher TE6): the same id, surface family or prompt, compared by the sealed store's index and the prompt's hash, never by reading a sealed question.

## Who imports or calls it

> [!note] Static evidence boundary
> “Calls” below means a direct call through a statically imported name that the AST can resolve. Registry, entry-point, reflection, and string-based dispatch can add runtime consumers.

- [[Reference/Modules/learnloop/followup_run/jobs|learnloop.followup_run.jobs]] — imports `module`; statically calls `OfferRefused`, `author_probe`, `commission_and_pin`, `commission_only`, `persist_item`
- [[Reference/Modules/learnloop/followup_run/lesson_delayed|learnloop.followup_run.lesson_delayed]] — imports `module`; statically calls `_template_and_card`, `gated_item`
- [[Reference/Modules/learnloop/followup_run/lesson_probe|learnloop.followup_run.lesson_probe]] — imports `module`; statically calls `_template_and_card`, `persist_item`

## Dependencies

### LearnLoop dependencies

- [[Reference/Modules/learnloop/clock|learnloop.clock]] — imports `Clock`, `utc_now_iso`; calls `utc_now_iso`
- [[Reference/Modules/learnloop/content/authoring/practice_leakage|learnloop.content.authoring.practice_leakage]] — imports `learner_visible_text`, `matching_phrases`, `reserved_payload_findings`, `text_digest`; calls `learner_visible_text`, `matching_phrases`, `reserved_payload_findings`, `text_digest`
- [[Reference/Modules/learnloop/db/repositories|learnloop.db.repositories]] — imports `Repository`
- [[Reference/Modules/learnloop/db/stores/lesson_delayed_sealed|learnloop.db.stores.lesson_delayed_sealed]] — imports `module`; calls `index`
- [[Reference/Modules/learnloop/diagnosis/ai_contracts|learnloop.diagnosis.ai_contracts]] — imports `FOLLOWUP_PROBE_PROMPT_VERSION`
- [[Reference/Modules/learnloop/diagnosis/causal_attribution|learnloop.diagnosis.causal_attribution]] — imports `with_open_set_arm`; calls `with_open_set_arm`
- [[Reference/Modules/learnloop/diagnosis/causal_probe_coherence|learnloop.diagnosis.causal_probe_coherence]] — imports `build_causal_hypothesis_set`, `transition_probe_candidate`; calls `build_causal_hypothesis_set`, `transition_probe_candidate`
- [[Reference/Modules/learnloop/diagnosis/causal_probe_commissioning|learnloop.diagnosis.causal_probe_commissioning]] — imports `commission_probe_instrument`, `support_scores`; calls `commission_probe_instrument`, `support_scores`
- [[Reference/Modules/learnloop/diagnosis/probe_episodes|learnloop.diagnosis.probe_episodes]] — imports `administered_surface_exclusions`; calls `administered_surface_exclusions`
- [[Reference/Modules/learnloop/diagnosis/probe_families|learnloop.diagnosis.probe_families]] — imports `DIALOGUE_MICROPROBE_V1`
- [[Reference/Modules/learnloop/diagnosis/probe_instance_generation|learnloop.diagnosis.probe_instance_generation]] — imports `LLM_GENERATOR_ID`, `LLM_GENERATOR_VERSION`, `applicable_families`, `ensure_instrument_card`, `family_measurement_intent`, `generated_instance_payload`, `instance_gate_errors`; calls `applicable_families`, `ensure_instrument_card`, `family_measurement_intent`, `generated_instance_payload`, `instance_gate_errors`
- [[Reference/Modules/learnloop/diagnosis/probe_offer|learnloop.diagnosis.probe_offer]] — imports `accept_probe_offer`; calls `accept_probe_offer`
- [[Reference/Modules/learnloop/followup_run/authoring|learnloop.followup_run.authoring]] — imports `AuthoredProbe`, `AuthoringRejected`, `QUESTION_MATCHES_RESERVED`, `build_context`, `causes_coverage`, `check_output`, `request_authored_probe`, `reserved_view`; calls `build_context`, `causes_coverage`, `check_output`, `request_authored_probe`, `reserved_view`
- [[Reference/Modules/learnloop/followup_run/contract_job|learnloop.followup_run.contract_job]] — imports `CorrectionDeferred`
- [[Reference/Modules/learnloop/followup_serve/identity|learnloop.followup_serve.identity]] — imports `module`; calls `item_revision`
- [[Reference/Modules/learnloop/followup_serve/publish|learnloop.followup_serve.publish]] — imports `publish_parked`; calls `publish_parked`

### Platform and third-party dependencies

- Standard library: `__future__`, `collections`, `dataclasses`, `datetime`, `json`, `typing`
- Third party: none imported directly

## Larger workflow participation

Use this module in context through:

- [[Initialize a Vault]]
- [[Start a Learning Cycle]]

Static participation evidence comes from [[Reference/Modules/learnloop/followup_run/jobs|learnloop.followup_run.jobs]], [[Reference/Modules/learnloop/followup_run/lesson_delayed|learnloop.followup_run.lesson_delayed]], [[Reference/Modules/learnloop/followup_run/lesson_probe|learnloop.followup_run.lesson_probe]].

The workflow notes own end-to-end sequencing; this reference owns only the module-level source map, contracts, and change surface.

## Tests that define behavior

- [tests/ih2_lessons_compete_helpers.py](../../../../../../tests/ih2_lessons_compete_helpers.py) — direct import
- [tests/test_followup_codex_review.py](../../../../../../tests/test_followup_codex_review.py) — direct import
  - `test_f3_a_crash_after_the_pin_ends_the_pin_with_the_retired_item`
- [tests/test_followup_reserved_only.py](../../../../../../tests/test_followup_reserved_only.py) — direct import
  - `test_f20_what_a_crashed_run_pinned_closes_with_the_exhausted_job`
- [tests/test_teacher_te6_content_access.py](../../../../../../tests/test_teacher_te6_content_access.py) — direct import
  - `test_the_shared_model_context_withholding_covers_it_until_it_is_answered`
- [tests/test_teacher_te6_opaque_metadata.py](../../../../../../tests/test_teacher_te6_opaque_metadata.py) — direct import
  - `test_the_authors_labels_stay_inside_the_seal`

## Modification guidance

- Make changes here when the responsibility remains admission within learnloop.followup_run; otherwise move the behavior to its owning boundary.
- Run the directly importing tests below, then the architecture/import-linter checks when imports or public ownership change.
- Treat `__all__` as an intentional compatibility surface and update consumers and documentation when it changes.

### Regeneration and review checklist

1. Modify [src/learnloop/followup_run/admission.py](../../../../../../src/learnloop/followup_run/admission.py) and its owning tests.
2. Regenerate [[Module Catalog]] so imports, symbols, source provenance, and test anchors remain current.
3. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_validate.py`.
4. If ownership or workflow behavior changed, update the linked canonical concept or workflow note—not a duplicate explanation here.
