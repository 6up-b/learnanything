---
title: "learnloop.teacher.displays"
type: "module-reference"
status: "current"
refactor_status: "ACTIVE"
version: "1.0.0"
source_path: "src/learnloop/teacher/displays.py"
source_paths:
  - "src/learnloop/teacher/displays.py"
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
  - "learnloop.teacher.displays module"
  - "src/learnloop/teacher/displays.py"
tags:
  - "docs/module"
  - "architecture/reference"
  - "refactor/active"
  - "layer/domain"
  - "package/learnloop-teacher"
---

# `learnloop.teacher.displays`

> [!info] Generated source reference
> Facts in this note are generated from the Python AST and repository tests, at the commit in [[Reference/_generated|Generated Reference Provenance]]. Purpose and change guidance are conservative inferences from those facts. Regenerate with `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_generate.py`; do not hand-edit generated sections.

Up: [[Reference/Modules/learnloop/teacher/_package|learnloop.teacher]] · Root: [[Module Catalog]] · Jump to [[#Public API|API]], [[#Who imports or calls it|callers]], [[#Tests that define behavior|tests]], or [[#Modification guidance|change guidance]].

## Why this module exists

`learnloop.teacher.displays` exists within [[Reference/Modules/learnloop/teacher/_package|learnloop.teacher]] to own the behavior summarized by its module contract: What a lesson displayed to the learner, read from its journal (teacher TE6's screen inputs; teacher v2 TE8a).

The authoritative system-level explanation remains in [[Architecture Overview]]; this note records where this source module participates rather than restating those concepts.

^module-purpose

## Source facts

| Fact | Value |
|---|---|
| Source | [src/learnloop/teacher/displays.py](../../../../../../src/learnloop/teacher/displays.py) |
| Source lines | 182 |
| Owning package | [[Reference/Modules/learnloop/teacher/_package|learnloop.teacher]] |
| Architecture layer | `domain` |
| Refactor status | `ACTIVE` |

## Public API

- `stored_turn(entry: Mapping[str, Any]) -> TeacherTurnV2` ([source](../../../../../../src/learnloop/teacher/displays.py), line 33) — A journalled teacher turn, parsed with the capabilities that admitted it.
- `turn_texts(turn_obj: TeacherTurnV1) -> list[tuple[str, str]]` ([source](../../../../../../src/learnloop/teacher/displays.py), line 44) — Every learner-facing text of a turn, by field (review F3): the message and its choices, a prediction, a check, plan statements (the map) and a close's recap.
- `displayed_texts(lesson: Mapping[str, Any], turns: Sequence[Mapping[str, Any]], *, extra: Sequence[str]=()) -> list[str]` ([source](../../../../../../src/learnloop/teacher/displays.py), line 68) — Everything the lesson displayed to the learner so far (module docstring), and ``extra``.
- `taught(shown: Sequence[str], passages: Mapping[str, Any]) -> list[str]` ([source](../../../../../../src/learnloop/teacher/displays.py), line 91) — What the lesson showed, its words and the passages they cited (a later question's answer is measured against them).
- `served_probe_items(turns: Sequence[Mapping[str, Any]]) -> list[str]` ([source](../../../../../../src/learnloop/teacher/displays.py), line 101) — Every probe item the lesson ever put in front of the learner (served, whatever became of it after: answered, or retired unanswered), in id order.
- `screen_inputs(vault: Any, lesson: Mapping[str, Any], turns: Sequence[Mapping[str, Any]], passages: Mapping[str, Any], minted: Sequence[str], recap: str | None, shown_items: Sequence[str]) -> dict[str, Any]` ([source](../../../../../../src/learnloop/teacher/displays.py), line 109) — TE6: what a generated delayed check is screened against: everything the lesson displayed with its cited passages and recap, its own check items and the vault items it showed.
- `book(turns: Sequence[Mapping[str, Any]]) -> SourceBook` ([source](../../../../../../src/learnloop/teacher/displays.py), line 140) — The lesson's source book: the passages its opening delivered and those its reads added since.
- `minted(turns: Sequence[Mapping[str, Any]]) -> dict[str, str]` ([source](../../../../../../src/learnloop/teacher/displays.py), line 151) — The lesson's own check items, by check.
- `screen_exposure(vault: Any, repository: Any, lesson_id: str) -> tuple[Any, int]` ([source](../../../../../../src/learnloop/teacher/displays.py), line 158) — TE8a: everything the lesson has displayed by now as TE6's screen reads it (``delayed_generated.Exposure``), and the lesson's latest turn: what a check committed by a partial receipt is screened against when it is served (in the caller's write transaction, so no turn is appended…

### Explicit exports

`__all__` declares:

- `book`
- `displayed_texts`
- `minted`
- `screen_exposure`
- `screen_inputs`
- `served_probe_items`
- `stored_turn`
- `taught`
- `turn_texts`

## Internal implementation anchors

No private top-level function or class definition is declared in this file.

## Who imports or calls it

> [!note] Static evidence boundary
> “Calls” below means a direct call through a statically imported name that the AST can resolve. Registry, entry-point, reflection, and string-based dispatch can add runtime consumers.

- [[Reference/Modules/learnloop/followup_run/lesson_delayed|learnloop.followup_run.lesson_delayed]] — imports `screen_exposure`; statically calls `screen_exposure`
- [[Reference/Modules/learnloop/teacher/service|learnloop.teacher.service]] — imports `module`

## Dependencies

### LearnLoop dependencies

- [[Reference/Modules/learnloop/algorithm_versions|learnloop.algorithm_versions]] — imports `open_lessons_on`; calls `open_lessons_on`
- [[Reference/Modules/learnloop/db/stores/lessons|learnloop.db.stores.lessons]] — imports `module`; calls `lesson`, `turns`
- [[Reference/Modules/learnloop/teacher/brief|learnloop.teacher.brief]] — imports `SourceBook`
- [[Reference/Modules/learnloop/teacher/contracts|learnloop.teacher.contracts]] — imports `CreateGoalLo`, `READ_ACTIONS`, `TeacherTurnV1`, `TeacherTurnV2`, `capabilities`, `parse_turn`; calls `capabilities`, `parse_turn`
- [[Reference/Modules/learnloop/teacher/delayed|learnloop.teacher.delayed]] — imports `module`; calls `shown_vault_items`
- [[Reference/Modules/learnloop/teacher/delayed_generated|learnloop.teacher.delayed_generated]] — imports `module`; calls `exposure_of`
- [[Reference/Modules/learnloop/teacher/guards|learnloop.teacher.guards]] — imports `module`; calls `cited_aliases`
- [[Reference/Modules/learnloop/teacher/probes|learnloop.teacher.probes]] — imports `module`; calls `probes`
- [[Reference/Modules/learnloop/teacher/topics|learnloop.teacher.topics]] — imports `module`; calls `proposal_text`
- [[Reference/Modules/learnloop/teacher/visuals|learnloop.teacher.visuals]] — imports `module`; calls `displayed`
- [[Reference/Modules/learnloop/vault/loader|learnloop.vault.loader]] — imports `load_vault`; calls `load_vault`

### Platform and third-party dependencies

- Standard library: `__future__`, `collections`, `typing`
- Third party: none imported directly

## Larger workflow participation

Use this module in context through:

- [[Initialize a Vault]]
- [[Start a Learning Cycle]]

Static participation evidence comes from [[Reference/Modules/learnloop/followup_run/lesson_delayed|learnloop.followup_run.lesson_delayed]], [[Reference/Modules/learnloop/teacher/service|learnloop.teacher.service]].

The workflow notes own end-to-end sequencing; this reference owns only the module-level source map, contracts, and change surface.

## Tests that define behavior

No test imports this module directly. These tests exercise a direct production consumer:

- [tests/test_teacher_te6_content_access.py](../../../../../../tests/test_teacher_te6_content_access.py) — imports consumer [[Reference/Modules/learnloop/followup_run/lesson_delayed|learnloop.followup_run.lesson_delayed]]
- [tests/display_accounting_helpers.py](../../../../../../tests/display_accounting_helpers.py) — imports consumer [[Reference/Modules/learnloop/teacher/service|learnloop.teacher.service]]
- [tests/figures_prefetch_review_fixes_helpers.py](../../../../../../tests/figures_prefetch_review_fixes_helpers.py) — imports consumer [[Reference/Modules/learnloop/teacher/service|learnloop.teacher.service]]
- [tests/identity_pins_helpers.py](../../../../../../tests/identity_pins_helpers.py) — imports consumer [[Reference/Modules/learnloop/teacher/service|learnloop.teacher.service]]
- [tests/lesson_steps_ls3_helpers.py](../../../../../../tests/lesson_steps_ls3_helpers.py) — imports consumer [[Reference/Modules/learnloop/teacher/service|learnloop.teacher.service]]
- [tests/live_dialogue_contract_helpers.py](../../../../../../tests/live_dialogue_contract_helpers.py) — imports consumer [[Reference/Modules/learnloop/teacher/service|learnloop.teacher.service]]
- [tests/reader_rw5d_p4b_teacher_visuals_helpers.py](../../../../../../tests/reader_rw5d_p4b_teacher_visuals_helpers.py) — imports consumer [[Reference/Modules/learnloop/teacher/service|learnloop.teacher.service]]
- [tests/teacher_fakes.py](../../../../../../tests/teacher_fakes.py) — imports consumer [[Reference/Modules/learnloop/teacher/service|learnloop.teacher.service]]
- [tests/teacher_te1_lesson_helpers.py](../../../../../../tests/teacher_te1_lesson_helpers.py) — imports consumer [[Reference/Modules/learnloop/teacher/service|learnloop.teacher.service]]
- [tests/teacher_te1_review_fixes_helpers.py](../../../../../../tests/teacher_te1_review_fixes_helpers.py) — imports consumer [[Reference/Modules/learnloop/teacher/service|learnloop.teacher.service]]
- [tests/teacher_te2_probes_helpers.py](../../../../../../tests/teacher_te2_probes_helpers.py) — imports consumer [[Reference/Modules/learnloop/teacher/service|learnloop.teacher.service]]
- [tests/teacher_te2log_receipt_helpers.py](../../../../../../tests/teacher_te2log_receipt_helpers.py) — imports consumer [[Reference/Modules/learnloop/teacher/service|learnloop.teacher.service]]

## Modification guidance

- Make changes here when the responsibility remains displays within learnloop.teacher; otherwise move the behavior to its owning boundary.
- Run the directly importing tests below, then the architecture/import-linter checks when imports or public ownership change.
- Treat `__all__` as an intentional compatibility surface and update consumers and documentation when it changes.

### Regeneration and review checklist

1. Modify [src/learnloop/teacher/displays.py](../../../../../../src/learnloop/teacher/displays.py) and its owning tests.
2. Regenerate [[Module Catalog]] so imports, symbols, source provenance, and test anchors remain current.
3. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_validate.py`.
4. If ownership or workflow behavior changed, update the linked canonical concept or workflow note—not a duplicate explanation here.
