---
title: "learnloop.teacher.incoming"
type: "module-reference"
status: "current"
refactor_status: "ACTIVE"
version: "1.0.0"
source_path: "src/learnloop/teacher/incoming.py"
source_paths:
  - "src/learnloop/teacher/incoming.py"
generated: true
generated_at: "2026-11-02"
package: "learnloop.teacher"
layer: "domain"
concepts:
  - "Architecture Overview"
workflows:
  - "Initialize a Vault"
  - "Start a Learning Cycle"
aliases:
  - "learnloop.teacher.incoming module"
  - "src/learnloop/teacher/incoming.py"
tags:
  - "docs/module"
  - "architecture/reference"
  - "refactor/active"
  - "layer/domain"
  - "package/learnloop-teacher"
---

# `learnloop.teacher.incoming`

> [!info] Generated source reference
> Facts in this note are generated from the Python AST and repository tests, at the commit in [[Reference/_generated|Generated Reference Provenance]]. Purpose and change guidance are conservative inferences from those facts. Regenerate with `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_generate.py`; do not hand-edit generated sections.

Up: [[Reference/Modules/learnloop/teacher/_package|learnloop.teacher]] · Root: [[Module Catalog]] · Jump to [[#Public API|API]], [[#Who imports or calls it|callers]], [[#Tests that define behavior|tests]], or [[#Modification guidance|change guidance]].

## Why this module exists

`learnloop.teacher.incoming` exists within [[Reference/Modules/learnloop/teacher/_package|learnloop.teacher]] to own the behavior summarized by its module contract: The learner's words first: an action's input, kept before any recovery or model-capable work of the action.

The authoritative system-level explanation remains in [[Architecture Overview]]; this note records where this source module participates rather than restating those concepts.

^module-purpose

## Source facts

| Fact | Value |
|---|---|
| Source | [src/learnloop/teacher/incoming.py](../../../../../../src/learnloop/teacher/incoming.py) |
| Source lines | 108 |
| Owning package | [[Reference/Modules/learnloop/teacher/_package|learnloop.teacher]] |
| Architecture layer | `domain` |
| Refactor status | `ACTIVE` |

## Public API

- `entries(repository: Any, lesson_id: str) -> list[dict[str, Any]]` ([source](../../../../../../src/learnloop/teacher/incoming.py), line 39) — The kept entries not consumed yet, oldest first.
- `words(entry: Mapping[str, Any]) -> str` ([source](../../../../../../src/learnloop/teacher/incoming.py), line 46)
- `kept_payload(action: str, payload: Mapping[str, Any]) -> dict[str, Any] | None` ([source](../../../../../../src/learnloop/teacher/incoming.py), line 51) — What ``action`` keeps of ``payload``; None for an action that keeps nothing, or no words to keep.
- `keep(repository: Any, lesson_id: str, action: str, payload: Mapping[str, Any]) -> str | None` ([source](../../../../../../src/learnloop/teacher/incoming.py), line 78) — Keep ``action``'s input (the same words again reuse their entry); its token, or None when nothing is kept.
- `resolve(repository: Any, lesson_id: str, consumed: Callable[[Mapping[str, Any]], bool]) -> None` ([source](../../../../../../src/learnloop/teacher/incoming.py), line 93) — Drop the entries ``consumed`` names (journaled, graded, or no longer anything to answer).
- `answer_for(pending: list[dict[str, Any]], ref_key: str, ref: str) -> dict[str, Any] | None` ([source](../../../../../../src/learnloop/teacher/incoming.py), line 102) — The latest kept answer to the check or question ``ref`` (``ref_key``: ``check_ref`` or ``probe_ref``).

### Module constants

- `INCOMING_PURPOSE` ([src/learnloop/teacher/incoming.py](../../../../../../src/learnloop/teacher/incoming.py), line 23)
- `KEPT_FIELDS` ([src/learnloop/teacher/incoming.py](../../../../../../src/learnloop/teacher/incoming.py), line 25)
- `FOR_THE_TEACHER` ([src/learnloop/teacher/incoming.py](../../../../../../src/learnloop/teacher/incoming.py), line 32)

## Internal implementation anchors

- `_key(lesson_id: str) -> str` ([source](../../../../../../src/learnloop/teacher/incoming.py), line 35)
- `_write(repository: Any, lesson_id: str, pending: list[dict[str, Any]]) -> None` ([source](../../../../../../src/learnloop/teacher/incoming.py), line 65)

## Who imports or calls it

> [!note] Static evidence boundary
> “Calls” below means a direct call through a statically imported name that the AST can resolve. Registry, entry-point, reflection, and string-based dispatch can add runtime consumers.

- [[Reference/Modules/learnloop/teacher/service|learnloop.teacher.service]] — imports `module`; statically calls `entries`, `keep`, `resolve`, `words`

## Dependencies

### LearnLoop dependencies

- [[Reference/Modules/learnloop/ids|learnloop.ids]] — imports `new_ulid`; calls `new_ulid`

### Platform and third-party dependencies

- Standard library: `__future__`, `collections`, `typing`
- Third party: none imported directly

## Larger workflow participation

Use this module in context through:

- [[Initialize a Vault]]
- [[Start a Learning Cycle]]

Static participation evidence comes from [[Reference/Modules/learnloop/teacher/service|learnloop.teacher.service]].

The workflow notes own end-to-end sequencing; this reference owns only the module-level source map, contracts, and change surface.

## Tests that define behavior

No test imports this module directly. These tests exercise a direct production consumer:

- [tests/display_accounting_helpers.py](../../../../../../tests/display_accounting_helpers.py) — imports consumer [[Reference/Modules/learnloop/teacher/service|learnloop.teacher.service]]
- [tests/figures_prefetch_review_fixes_helpers.py](../../../../../../tests/figures_prefetch_review_fixes_helpers.py) — imports consumer [[Reference/Modules/learnloop/teacher/service|learnloop.teacher.service]]
- [tests/identity_pins_helpers.py](../../../../../../tests/identity_pins_helpers.py) — imports consumer [[Reference/Modules/learnloop/teacher/service|learnloop.teacher.service]]
- [tests/live_dialogue_contract_helpers.py](../../../../../../tests/live_dialogue_contract_helpers.py) — imports consumer [[Reference/Modules/learnloop/teacher/service|learnloop.teacher.service]]
- [tests/reader_rw5d_p4b_teacher_visuals_helpers.py](../../../../../../tests/reader_rw5d_p4b_teacher_visuals_helpers.py) — imports consumer [[Reference/Modules/learnloop/teacher/service|learnloop.teacher.service]]
- [tests/teacher_fakes.py](../../../../../../tests/teacher_fakes.py) — imports consumer [[Reference/Modules/learnloop/teacher/service|learnloop.teacher.service]]
- [tests/teacher_te1_lesson_helpers.py](../../../../../../tests/teacher_te1_lesson_helpers.py) — imports consumer [[Reference/Modules/learnloop/teacher/service|learnloop.teacher.service]]
- [tests/teacher_te1_review_fixes_helpers.py](../../../../../../tests/teacher_te1_review_fixes_helpers.py) — imports consumer [[Reference/Modules/learnloop/teacher/service|learnloop.teacher.service]]
- [tests/teacher_te2_probes_helpers.py](../../../../../../tests/teacher_te2_probes_helpers.py) — imports consumer [[Reference/Modules/learnloop/teacher/service|learnloop.teacher.service]]
- [tests/teacher_te2log_receipt_helpers.py](../../../../../../tests/teacher_te2log_receipt_helpers.py) — imports consumer [[Reference/Modules/learnloop/teacher/service|learnloop.teacher.service]]
- [tests/test_data_capture_a6_delayed_pick.py](../../../../../../tests/test_data_capture_a6_delayed_pick.py) — imports consumer [[Reference/Modules/learnloop/teacher/service|learnloop.teacher.service]]
- [tests/test_figure_build_golden.py](../../../../../../tests/test_figure_build_golden.py) — imports consumer [[Reference/Modules/learnloop/teacher/service|learnloop.teacher.service]]

## Modification guidance

- Make changes here when the responsibility remains incoming within learnloop.teacher; otherwise move the behavior to its owning boundary.
- Run the directly importing tests below, then the architecture/import-linter checks when imports or public ownership change.

### Regeneration and review checklist

1. Modify [src/learnloop/teacher/incoming.py](../../../../../../src/learnloop/teacher/incoming.py) and its owning tests.
2. Regenerate [[Module Catalog]] so imports, symbols, source provenance, and test anchors remain current.
3. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_validate.py`.
4. If ownership or workflow behavior changed, update the linked canonical concept or workflow note—not a duplicate explanation here.
