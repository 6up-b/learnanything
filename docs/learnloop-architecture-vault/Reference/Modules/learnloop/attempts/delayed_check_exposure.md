---
title: "learnloop.attempts.delayed_check_exposure"
type: "module-reference"
status: "current"
refactor_status: "ACTIVE"
version: "1.0.0"
source_path: "src/learnloop/attempts/delayed_check_exposure.py"
source_paths:
  - "src/learnloop/attempts/delayed_check_exposure.py"
generated: true
generated_at: "2026-11-02"
package: "learnloop.attempts"
layer: "domain"
concepts:
  - "Learning System"
workflows:
  - "Process Model Output"
  - "Inspect Persistent State"
aliases:
  - "learnloop.attempts.delayed_check_exposure module"
  - "src/learnloop/attempts/delayed_check_exposure.py"
tags:
  - "docs/module"
  - "architecture/reference"
  - "refactor/active"
  - "layer/domain"
  - "package/learnloop-attempts"
---

# `learnloop.attempts.delayed_check_exposure`

> [!info] Generated source reference
> Facts in this note are generated from the Python AST and repository tests, at the commit in [[Reference/_generated|Generated Reference Provenance]]. Purpose and change guidance are conservative inferences from those facts. Regenerate with `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_generate.py`; do not hand-edit generated sections.

Up: [[Reference/Modules/learnloop/attempts/_package|learnloop.attempts]] · Root: [[Module Catalog]] · Jump to [[#Public API|API]], [[#Who imports or calls it|callers]], [[#Tests that define behavior|tests]], or [[#Modification guidance|change guidance]].

## Why this module exists

`learnloop.attempts.delayed_check_exposure` exists within [[Reference/Modules/learnloop/attempts/_package|learnloop.attempts]] to own the behavior summarized by its module contract: Whether a lesson's generated delayed check can still be taken cold (teacher TE6; spec_teacher_v2 §7.2 step 4).

The authoritative system-level explanation remains in [[Learning System]]; this note records where this source module participates rather than restating those concepts.

^module-purpose

## Source facts

| Fact | Value |
|---|---|
| Source | [src/learnloop/attempts/delayed_check_exposure.py](../../../../../../src/learnloop/attempts/delayed_check_exposure.py) |
| Source lines | 167 |
| Owning package | [[Reference/Modules/learnloop/attempts/_package|learnloop.attempts]] |
| Architecture layer | `domain` |
| Refactor status | `ACTIVE` |

## Public API

- `topic_exposure(repository: Any, *, item_id: str, learning_object_id: str, lesson_id: str, since: str, now: str, submission: tuple[str | None, str | None] | None=None) -> str | None` ([source](../../../../../../src/learnloop/attempts/delayed_check_exposure.py), line 26) — Why the check can no longer be taken cold at ``now`` (its topic shown since ``since``), or None.
- `answer_exposure(repository: Any, item_id: str, *, at: str, submission: tuple[str | None, str | None] | None=None) -> dict[str, Any] | None` ([source](../../../../../../src/learnloop/attempts/delayed_check_exposure.py), line 89) — An answer to a ready generated delayed check, at ``at``: the check and why the answer is not cold, or None (not such a check, or cold).
- `record_answer_exposure(repository: Any, exposure: dict[str, Any], *, attempt_id: str, algorithm_version: str, clock: Clock | None=None) -> bool` ([source](../../../../../../src/learnloop/attempts/delayed_check_exposure.py), line 123) — The exposure an answer found, on the check's ledger with the attempt (``exposed``, at most once).
- `for_live_answer(vault: Any, repository: Any, attempt: Any, *, clock: Clock | None=None) -> dict[str, Any] | None` ([source](../../../../../../src/learnloop/attempts/delayed_check_exposure.py), line 137) — ``apply_attempt``'s question for a live answer (its ``ApplyAttemptInput``): :func:`answer_exposure` at the vault's tag from mvp-0.80; None on replay, which reads the recorded attempt (``primed``) instead.
- `primed_if_exposed(vault: Any, repository: Any, attempt: Any, *, clock: Clock | None=None) -> tuple[Any, dict[str, Any] | None]` ([source](../../../../../../src/learnloop/attempts/delayed_check_exposure.py), line 149) — The attempt to apply (recorded ``primed`` when its check was exposed since its commitment) and the exposure found (:func:`for_live_answer`), for :func:`record` once the attempt is written.
- `record(vault: Any, repository: Any, exposure: dict[str, Any], attempt_id: str, *, clock: Clock | None=None) -> bool` ([source](../../../../../../src/learnloop/attempts/delayed_check_exposure.py), line 160)

### Module constants

- `ANSWER_SHOWN_SINCE` ([src/learnloop/attempts/delayed_check_exposure.py](../../../../../../src/learnloop/attempts/delayed_check_exposure.py), line 22)
- `RETAUGHT_SINCE` ([src/learnloop/attempts/delayed_check_exposure.py](../../../../../../src/learnloop/attempts/delayed_check_exposure.py), line 23)

### Explicit exports

`__all__` declares:

- `ANSWER_SHOWN_SINCE`
- `RETAUGHT_SINCE`
- `answer_exposure`
- `for_live_answer`
- `primed_if_exposed`
- `record`
- `record_answer_exposure`
- `topic_exposure`

## Internal implementation anchors

No private top-level function or class definition is declared in this file.

## Who imports or calls it

> [!note] Static evidence boundary
> “Calls” below means a direct call through a statically imported name that the AST can resolve. Registry, entry-point, reflection, and string-based dispatch can add runtime consumers.

- [[Reference/Modules/learnloop/attempts/attempts|learnloop.attempts.attempts]] — imports `module`; statically calls `primed_if_exposed`, `record`
- [[Reference/Modules/learnloop/scheduling/lesson_delayed|learnloop.scheduling.lesson_delayed]] — imports `topic_exposure`; statically calls `topic_exposure`

## Dependencies

### LearnLoop dependencies

- [[Reference/Modules/learnloop/algorithm_versions|learnloop.algorithm_versions]] — imports `delayed_generated_on`; calls `delayed_generated_on`
- [[Reference/Modules/learnloop/attempts/reveal_ledger|learnloop.attempts.reveal_ledger]] — imports `production_admissibility`; calls `production_admissibility`
- [[Reference/Modules/learnloop/clock|learnloop.clock]] — imports `Clock`, `utc_now_iso`; calls `utc_now_iso`
- [[Reference/Modules/learnloop/db/stores/lessons|learnloop.db.stores.lessons]] — imports `module`; calls `delayed_events`, `insert_delayed_event`
- [[Reference/Modules/learnloop/serve_eligibility|learnloop.serve_eligibility]] — imports `AUTO_PRIME_REVEAL_THRESHOLD`, `disclosure_identity`, `is_own_disclosure`; calls `disclosure_identity`, `is_own_disclosure`

### Platform and third-party dependencies

- Standard library: `__future__`, `dataclasses`, `math`, `typing`
- Third party: none imported directly

## Larger workflow participation

Use this module in context through:

- [[Process Model Output]]
- [[Inspect Persistent State]]

Static participation evidence comes from [[Reference/Modules/learnloop/attempts/attempts|learnloop.attempts.attempts]], [[Reference/Modules/learnloop/scheduling/lesson_delayed|learnloop.scheduling.lesson_delayed]].

The workflow notes own end-to-end sequencing; this reference owns only the module-level source map, contracts, and change surface.

## Tests that define behavior

No test imports this module directly. These tests exercise a direct production consumer:

- [tests/ad23_contract_helpers.py](../../../../../../tests/ad23_contract_helpers.py) — imports consumer [[Reference/Modules/learnloop/attempts/attempts|learnloop.attempts.attempts]]
- [tests/ad23_fakes.py](../../../../../../tests/ad23_fakes.py) — imports consumer [[Reference/Modules/learnloop/attempts/attempts|learnloop.attempts.attempts]]
- [tests/assumed_known_helpers.py](../../../../../../tests/assumed_known_helpers.py) — imports consumer [[Reference/Modules/learnloop/attempts/attempts|learnloop.attempts.attempts]]
- [tests/causal_cold_outcomes_helpers.py](../../../../../../tests/causal_cold_outcomes_helpers.py) — imports consumer [[Reference/Modules/learnloop/attempts/attempts|learnloop.attempts.attempts]]
- [tests/causal_factor_deferral_helpers.py](../../../../../../tests/causal_factor_deferral_helpers.py) — imports consumer [[Reference/Modules/learnloop/attempts/attempts|learnloop.attempts.attempts]]
- [tests/causal_p2_acceptance_helpers.py](../../../../../../tests/causal_p2_acceptance_helpers.py) — imports consumer [[Reference/Modules/learnloop/attempts/attempts|learnloop.attempts.attempts]]
- [tests/certification_cold_probe_helpers.py](../../../../../../tests/certification_cold_probe_helpers.py) — imports consumer [[Reference/Modules/learnloop/attempts/attempts|learnloop.attempts.attempts]]
- [tests/cold_retry_reschedule_helpers.py](../../../../../../tests/cold_retry_reschedule_helpers.py) — imports consumer [[Reference/Modules/learnloop/attempts/attempts|learnloop.attempts.attempts]]
- [tests/diagnosis_journey_helpers.py](../../../../../../tests/diagnosis_journey_helpers.py) — imports consumer [[Reference/Modules/learnloop/attempts/attempts|learnloop.attempts.attempts]]
- [tests/diagnosis_split_helpers.py](../../../../../../tests/diagnosis_split_helpers.py) — imports consumer [[Reference/Modules/learnloop/attempts/attempts|learnloop.attempts.attempts]]
- [tests/diagnostic_augmentation_helpers.py](../../../../../../tests/diagnostic_augmentation_helpers.py) — imports consumer [[Reference/Modules/learnloop/attempts/attempts|learnloop.attempts.attempts]]
- [tests/diagnostic_probe_single_use_helpers.py](../../../../../../tests/diagnostic_probe_single_use_helpers.py) — imports consumer [[Reference/Modules/learnloop/attempts/attempts|learnloop.attempts.attempts]]

## Modification guidance

- Change delayed check exposure policy here when attempts owns the invariant; expose cross-domain use through public names and avoid new private or function-local dependency edges.
- Run the directly importing tests below, then the architecture/import-linter checks when imports or public ownership change.
- Treat `__all__` as an intentional compatibility surface and update consumers and documentation when it changes.

### Regeneration and review checklist

1. Modify [src/learnloop/attempts/delayed_check_exposure.py](../../../../../../src/learnloop/attempts/delayed_check_exposure.py) and its owning tests.
2. Regenerate [[Module Catalog]] so imports, symbols, source provenance, and test anchors remain current.
3. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_validate.py`.
4. If ownership or workflow behavior changed, update the linked canonical concept or workflow note—not a duplicate explanation here.
