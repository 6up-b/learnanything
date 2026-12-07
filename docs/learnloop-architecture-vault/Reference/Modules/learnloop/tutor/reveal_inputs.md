---
title: "learnloop.tutor.reveal_inputs"
type: "module-reference"
status: "current"
refactor_status: "ACTIVE"
version: "1.0.0"
source_path: "src/learnloop/tutor/reveal_inputs.py"
source_paths:
  - "src/learnloop/tutor/reveal_inputs.py"
generated: true
generated_at: "2026-11-02"
package: "learnloop.tutor"
layer: "domain"
concepts:
  - "Learning System"
  - "AI Architecture"
workflows:
  - "Tutor and Teach-Back Workflow"
aliases:
  - "learnloop.tutor.reveal_inputs module"
  - "src/learnloop/tutor/reveal_inputs.py"
tags:
  - "docs/module"
  - "architecture/reference"
  - "refactor/active"
  - "layer/domain"
  - "package/learnloop-tutor"
---

# `learnloop.tutor.reveal_inputs`

> [!info] Generated source reference
> Facts in this note are generated from the Python AST and repository tests, at the commit in [[Reference/_generated|Generated Reference Provenance]]. Purpose and change guidance are conservative inferences from those facts. Regenerate with `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_generate.py`; do not hand-edit generated sections.

Up: [[Reference/Modules/learnloop/tutor/_package|learnloop.tutor]] · Root: [[Module Catalog]] · Jump to [[#Public API|API]], [[#Who imports or calls it|callers]], [[#Tests that define behavior|tests]], or [[#Modification guidance|change guidance]].

## Why this module exists

`learnloop.tutor.reveal_inputs` exists within [[Reference/Modules/learnloop/tutor/_package|learnloop.tutor]] to own the behavior summarized by its module contract: The reveal judgment's input for a shown tutor reply, recorded when the reply is shown.

The authoritative system-level explanation remains in [[Learning System]], [[AI Architecture]]; this note records where this source module participates rather than restating those concepts.

^module-purpose

## Source facts

| Fact | Value |
|---|---|
| Source | [src/learnloop/tutor/reveal_inputs.py](../../../../../../src/learnloop/tutor/reveal_inputs.py) |
| Source lines | 100 |
| Owning package | [[Reference/Modules/learnloop/tutor/_package|learnloop.tutor]] |
| Architecture layer | `domain` |
| Refactor status | `ACTIVE` |

## Public API

- `shown_text(answer_md: str, citations: list[dict[str, Any]], displayed: str) -> str` ([source](../../../../../../src/learnloop/tutor/reveal_inputs.py), line 37) — Everything a tutor reply showed as text: ``displayed`` and each citation's label and chip excerpt.
- `display_input(vault: Any, repository: Any, event: dict[str, Any], *, draft_md: str | None=None) -> tuple[dict[str, Any], str | None] | None` ([source](../../../../../../src/learnloop/tutor/reveal_inputs.py), line 45) — A stored reply's judgment input and the contract it was pinned to; None when the reply is not a judged display (no item, not answered, or a withheld worked answer, which showed nothing).
- `record_display_input(vault: Any, repository: Any, event_id: str, *, draft_md: str | None=None, clock: Clock | None=None) -> bool` ([source](../../../../../../src/learnloop/tutor/reveal_inputs.py), line 79) — Record a just-shown reply's judgment input; False when it is not a judged display.

### Module constants

- `LOG` ([src/learnloop/tutor/reveal_inputs.py](../../../../../../src/learnloop/tutor/reveal_inputs.py), line 22)
- `DISPLAY_KIND` ([src/learnloop/tutor/reveal_inputs.py](../../../../../../src/learnloop/tutor/reveal_inputs.py), line 24)

### Explicit exports

`__all__` declares:

- `DISPLAY_KIND`
- `display_input`
- `record_display_input`
- `shown_text`

## Internal implementation anchors

- `_contract(vault: Any, repository: Any, event: dict[str, Any]) -> tuple[dict[str, Any], str | None]` ([source](../../../../../../src/learnloop/tutor/reveal_inputs.py), line 27)

## Who imports or calls it

> [!note] Static evidence boundary
> “Calls” below means a direct call through a statically imported name that the AST can resolve. Registry, entry-point, reflection, and string-based dispatch can add runtime consumers.

- [[Reference/Modules/learnloop/tutor/tutor_qa|learnloop.tutor.tutor_qa]] — imports `record_display_input`; statically calls `record_display_input`

## Dependencies

### LearnLoop dependencies

- [[Reference/Modules/learnloop/clock|learnloop.clock]] — imports `Clock`, `utc_now_iso`; calls `utc_now_iso`
- [[Reference/Modules/learnloop/db/stores/reveal_verdicts|learnloop.db.stores.reveal_verdicts]] — imports `record_input`; calls `record_input`
- [[Reference/Modules/learnloop/learner/assessment_contracts|learnloop.learner.assessment_contracts]] — imports `compile_assessment_contract`; calls `compile_assessment_contract`
- [[Reference/Modules/learnloop/tutor/reader_modes|learnloop.tutor.reader_modes]] — imports `displayed_text`; calls `displayed_text`
- [[Reference/Modules/learnloop/tutor/tutor_qa|learnloop.tutor.tutor_qa]] — imports `answer_withheld`, `states_key`; calls `answer_withheld`, `states_key`

### Platform and third-party dependencies

- Standard library: `__future__`, `logging`, `typing`
- Third party: none imported directly

## Larger workflow participation

Use this module in context through:

- [[Tutor and Teach-Back Workflow]]

Static participation evidence comes from [[Reference/Modules/learnloop/tutor/tutor_qa|learnloop.tutor.tutor_qa]].

The workflow notes own end-to-end sequencing; this reference owns only the module-level source map, contracts, and change surface.

## Tests that define behavior

No test imports this module directly. These tests exercise a direct production consumer:

- [tests/display_accounting_helpers.py](../../../../../../tests/display_accounting_helpers.py) — imports consumer [[Reference/Modules/learnloop/tutor/tutor_qa|learnloop.tutor.tutor_qa]]
- [tests/figure_offers_helpers.py](../../../../../../tests/figure_offers_helpers.py) — imports consumer [[Reference/Modules/learnloop/tutor/tutor_qa|learnloop.tutor.tutor_qa]]
- [tests/learner_text_gaps_helpers.py](../../../../../../tests/learner_text_gaps_helpers.py) — imports consumer [[Reference/Modules/learnloop/tutor/tutor_qa|learnloop.tutor.tutor_qa]]
- [tests/learner_text_gaps_review_helpers.py](../../../../../../tests/learner_text_gaps_review_helpers.py) — imports consumer [[Reference/Modules/learnloop/tutor/tutor_qa|learnloop.tutor.tutor_qa]]
- [tests/reader_ca2_astra_handoff_helpers.py](../../../../../../tests/reader_ca2_astra_handoff_helpers.py) — imports consumer [[Reference/Modules/learnloop/tutor/tutor_qa|learnloop.tutor.tutor_qa]]
- [tests/reveal_verdict_fakes.py](../../../../../../tests/reveal_verdict_fakes.py) — imports consumer [[Reference/Modules/learnloop/tutor/tutor_qa|learnloop.tutor.tutor_qa]]
- [tests/source_retrieval_tutor_helpers.py](../../../../../../tests/source_retrieval_tutor_helpers.py) — imports consumer [[Reference/Modules/learnloop/tutor/tutor_qa|learnloop.tutor.tutor_qa]]
- [tests/teacher_te0_confidence_events_helpers.py](../../../../../../tests/teacher_te0_confidence_events_helpers.py) — imports consumer [[Reference/Modules/learnloop/tutor/tutor_qa|learnloop.tutor.tutor_qa]]
- [tests/test_ad1_fix_round4.py](../../../../../../tests/test_ad1_fix_round4.py) — imports consumer [[Reference/Modules/learnloop/tutor/tutor_qa|learnloop.tutor.tutor_qa]]
- [tests/test_assessment_hold.py](../../../../../../tests/test_assessment_hold.py) — imports consumer [[Reference/Modules/learnloop/tutor/tutor_qa|learnloop.tutor.tutor_qa]]
- [tests/test_batch3_landing.py](../../../../../../tests/test_batch3_landing.py) — imports consumer [[Reference/Modules/learnloop/tutor/tutor_qa|learnloop.tutor.tutor_qa]]
- [tests/test_capture_route_recovery.py](../../../../../../tests/test_capture_route_recovery.py) — imports consumer [[Reference/Modules/learnloop/tutor/tutor_qa|learnloop.tutor.tutor_qa]]

## Modification guidance

- Change reveal inputs policy here when tutor owns the invariant; expose cross-domain use through public names and avoid new private or function-local dependency edges.
- Run the directly importing tests below, then the architecture/import-linter checks when imports or public ownership change.
- Treat `__all__` as an intentional compatibility surface and update consumers and documentation when it changes.

### Regeneration and review checklist

1. Modify [src/learnloop/tutor/reveal_inputs.py](../../../../../../src/learnloop/tutor/reveal_inputs.py) and its owning tests.
2. Regenerate [[Module Catalog]] so imports, symbols, source provenance, and test anchors remain current.
3. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_validate.py`.
4. If ownership or workflow behavior changed, update the linked canonical concept or workflow note—not a duplicate explanation here.
