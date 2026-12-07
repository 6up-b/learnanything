---
title: "learnloop.attempts.reveal_decisions"
type: "module-reference"
status: "current"
refactor_status: "ACTIVE"
version: "1.0.0"
source_path: "src/learnloop/attempts/reveal_decisions.py"
source_paths:
  - "src/learnloop/attempts/reveal_decisions.py"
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
  - "learnloop.attempts.reveal_decisions module"
  - "src/learnloop/attempts/reveal_decisions.py"
tags:
  - "docs/module"
  - "architecture/reference"
  - "refactor/active"
  - "layer/domain"
  - "package/learnloop-attempts"
---

# `learnloop.attempts.reveal_decisions`

> [!info] Generated source reference
> Facts in this note are generated from the Python AST and repository tests, at the commit in [[Reference/_generated|Generated Reference Provenance]]. Purpose and change guidance are conservative inferences from those facts. Regenerate with `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_generate.py`; do not hand-edit generated sections.

Up: [[Reference/Modules/learnloop/attempts/_package|learnloop.attempts]] · Root: [[Module Catalog]] · Jump to [[#Public API|API]], [[#Who imports or calls it|callers]], [[#Tests that define behavior|tests]], or [[#Modification guidance|change guidance]].

## Why this module exists

`learnloop.attempts.reveal_decisions` exists within [[Reference/Modules/learnloop/attempts/_package|learnloop.attempts]] to own the behavior summarized by its module contract: What a submission knew of the reveal verdicts, and the record it keeps of it.

The authoritative system-level explanation remains in [[Learning System]]; this note records where this source module participates rather than restating those concepts.

^module-purpose

## Source facts

| Fact | Value |
|---|---|
| Source | [src/learnloop/attempts/reveal_decisions.py](../../../../../../src/learnloop/attempts/reveal_decisions.py) |
| Source lines | 84 |
| Owning package | [[Reference/Modules/learnloop/attempts/_package|learnloop.attempts]] |
| Architecture layer | `domain` |
| Refactor status | `ACTIVE` |

## Public API

- `stamp_watermark(repository: Any, draft: Any) -> Any` ([source](../../../../../../src/learnloop/attempts/reveal_decisions.py), line 22) — ``draft`` with the watermark it decides by (the largest verdict sequence now), once; unchanged below the tag.
- `decision_knowledge(repository: Any, draft: Any) -> Knowledge` ([source](../../../../../../src/learnloop/attempts/reveal_decisions.py), line 31) — What a submission's decision reads: the verdicts at or below its watermark (live before it is stamped); none below the tag.
- `record_attempt_knowledge(repository: Any, attempt_id: str, draft: Any, *, clock: Clock | None=None) -> None` ([source](../../../../../../src/learnloop/attempts/reveal_decisions.py), line 41) — Record what the attempt knew, in its transaction.
- `primed_by(draft: Any) -> str | None` ([source](../../../../../../src/learnloop/attempts/reveal_decisions.py), line 53)
- `payload_reveal_facts(draft: Any) -> dict[str, Any]` ([source](../../../../../../src/learnloop/attempts/reveal_decisions.py), line 59) — The attempt's debug payload keys for what decided it, where verdicts were in force (none otherwise, so a payload with no verdict is unchanged).
- `replayed_reveal_facts(payload: Mapping[str, Any]) -> dict[str, Any]` ([source](../../../../../../src/learnloop/attempts/reveal_decisions.py), line 69) — The replay draft's reveal facts, read back from the recorded payload (never re-derived).

### Explicit exports

`__all__` declares:

- `decision_knowledge`
- `payload_reveal_facts`
- `primed_by`
- `record_attempt_knowledge`
- `replayed_reveal_facts`
- `stamp_watermark`

## Internal implementation anchors

No private top-level function or class definition is declared in this file.

## Who imports or calls it

> [!note] Static evidence boundary
> “Calls” below means a direct call through a statically imported name that the AST can resolve. Registry, entry-point, reflection, and string-based dispatch can add runtime consumers.

- [[Reference/Modules/learnloop/attempts/attempts|learnloop.attempts.attempts]] — imports `decision_knowledge`, `payload_reveal_facts`, `record_attempt_knowledge`, `replayed_reveal_facts`, `stamp_watermark`; statically calls `decision_knowledge`, `payload_reveal_facts`, `record_attempt_knowledge`, `replayed_reveal_facts`, `stamp_watermark`

## Dependencies

### LearnLoop dependencies

- [[Reference/Modules/learnloop/clock|learnloop.clock]] — imports `Clock`, `utc_now_iso`; calls `utc_now_iso`
- [[Reference/Modules/learnloop/db/stores/reveal_verdicts|learnloop.db.stores.reveal_verdicts]] — imports `current_watermark`, `record_watermark`; calls `current_watermark`, `record_watermark`
- [[Reference/Modules/learnloop/serve_eligibility|learnloop.serve_eligibility]] — imports `Knowledge`, `LIVE`, `repository_knowledge`, `through`; calls `repository_knowledge`, `through`

### Platform and third-party dependencies

- Standard library: `__future__`, `collections`, `dataclasses`, `typing`
- Third party: none imported directly

## Larger workflow participation

Use this module in context through:

- [[Process Model Output]]
- [[Inspect Persistent State]]

Static participation evidence comes from [[Reference/Modules/learnloop/attempts/attempts|learnloop.attempts.attempts]].

The workflow notes own end-to-end sequencing; this reference owns only the module-level source map, contracts, and change surface.

## Tests that define behavior

No test imports this module directly. These tests exercise a direct production consumer:

- [tests/ad23_contract_helpers.py](../../../../../../tests/ad23_contract_helpers.py) — imports consumer [[Reference/Modules/learnloop/attempts/attempts|learnloop.attempts.attempts]]
- [tests/ad23_fakes.py](../../../../../../tests/ad23_fakes.py) — imports consumer [[Reference/Modules/learnloop/attempts/attempts|learnloop.attempts.attempts]]
- [tests/assessment_hold_helpers.py](../../../../../../tests/assessment_hold_helpers.py) — imports consumer [[Reference/Modules/learnloop/attempts/attempts|learnloop.attempts.attempts]]
- [tests/assumed_known_helpers.py](../../../../../../tests/assumed_known_helpers.py) — imports consumer [[Reference/Modules/learnloop/attempts/attempts|learnloop.attempts.attempts]]
- [tests/causal_cold_outcomes_helpers.py](../../../../../../tests/causal_cold_outcomes_helpers.py) — imports consumer [[Reference/Modules/learnloop/attempts/attempts|learnloop.attempts.attempts]]
- [tests/causal_factor_deferral_helpers.py](../../../../../../tests/causal_factor_deferral_helpers.py) — imports consumer [[Reference/Modules/learnloop/attempts/attempts|learnloop.attempts.attempts]]
- [tests/causal_p2_acceptance_helpers.py](../../../../../../tests/causal_p2_acceptance_helpers.py) — imports consumer [[Reference/Modules/learnloop/attempts/attempts|learnloop.attempts.attempts]]
- [tests/certification_cold_probe_helpers.py](../../../../../../tests/certification_cold_probe_helpers.py) — imports consumer [[Reference/Modules/learnloop/attempts/attempts|learnloop.attempts.attempts]]
- [tests/cold_retry_reschedule_helpers.py](../../../../../../tests/cold_retry_reschedule_helpers.py) — imports consumer [[Reference/Modules/learnloop/attempts/attempts|learnloop.attempts.attempts]]
- [tests/diagnosis_journey_helpers.py](../../../../../../tests/diagnosis_journey_helpers.py) — imports consumer [[Reference/Modules/learnloop/attempts/attempts|learnloop.attempts.attempts]]
- [tests/diagnosis_split_helpers.py](../../../../../../tests/diagnosis_split_helpers.py) — imports consumer [[Reference/Modules/learnloop/attempts/attempts|learnloop.attempts.attempts]]
- [tests/diagnostic_augmentation_helpers.py](../../../../../../tests/diagnostic_augmentation_helpers.py) — imports consumer [[Reference/Modules/learnloop/attempts/attempts|learnloop.attempts.attempts]]

## Modification guidance

- Change reveal decisions policy here when attempts owns the invariant; expose cross-domain use through public names and avoid new private or function-local dependency edges.
- Run the directly importing tests below, then the architecture/import-linter checks when imports or public ownership change.
- Treat `__all__` as an intentional compatibility surface and update consumers and documentation when it changes.

### Regeneration and review checklist

1. Modify [src/learnloop/attempts/reveal_decisions.py](../../../../../../src/learnloop/attempts/reveal_decisions.py) and its owning tests.
2. Regenerate [[Module Catalog]] so imports, symbols, source provenance, and test anchors remain current.
3. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_validate.py`.
4. If ownership or workflow behavior changed, update the linked canonical concept or workflow note—not a duplicate explanation here.
