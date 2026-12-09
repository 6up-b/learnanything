---
title: "learnloop.teacher.delayed"
type: "module-reference"
status: "current"
refactor_status: "ACTIVE"
version: "1.0.0"
source_path: "src/learnloop/teacher/delayed.py"
source_paths:
  - "src/learnloop/teacher/delayed.py"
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
  - "learnloop.teacher.delayed module"
  - "src/learnloop/teacher/delayed.py"
tags:
  - "docs/module"
  - "architecture/reference"
  - "refactor/active"
  - "layer/domain"
  - "package/learnloop-teacher"
---

# `learnloop.teacher.delayed`

> [!info] Generated source reference
> Facts in this note are generated from the Python AST and repository tests, at the commit in [[Reference/_generated|Generated Reference Provenance]]. Purpose and change guidance are conservative inferences from those facts. Regenerate with `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_generate.py`; do not hand-edit generated sections.

Up: [[Reference/Modules/learnloop/teacher/_package|learnloop.teacher]] · Root: [[Module Catalog]] · Jump to [[#Public API|API]], [[#Who imports or calls it|callers]], [[#Tests that define behavior|tests]], or [[#Modification guidance|change guidance]].

## Why this module exists

`learnloop.teacher.delayed` exists within [[Reference/Modules/learnloop/teacher/_package|learnloop.teacher]] to own the behavior summarized by its module contract: Delayed cold and transfer checks (spec_teacher_v1 §13): code picks the items and the dates, never the model.

The authoritative system-level explanation remains in [[Architecture Overview]]; this note records where this source module participates rather than restating those concepts.

^module-purpose

## Source facts

| Fact | Value |
|---|---|
| Source | [src/learnloop/teacher/delayed.py](../../../../../../src/learnloop/teacher/delayed.py) |
| Source lines | 386 |
| Owning package | [[Reference/Modules/learnloop/teacher/_package|learnloop.teacher]] |
| Architecture layer | `domain` |
| Refactor status | `ACTIVE` |

## Public API

- `question_overlap(shown: str, question: str) -> float` ([source](../../../../../../src/learnloop/teacher/delayed.py), line 70) — The share of a question's word pairs (numbers kept: a matrix is part of the question) that the shown text contains, in 0..1: 1 for a question reproduced as it stands, near 0 for teaching that only shares its topic's vocabulary.
- `shown_vault_items(vault: Any, texts: Iterable[str]) -> list[str]` ([source](../../../../../../src/learnloop/teacher/delayed.py), line 81) — Vault items whose question the lesson's displayed text reproduces (a vault question reused as a check, or quoted in teaching), at the house exposure threshold (the auto-prime rule), in id order.
- `taught_facets(vault: Any, learning_object_ids: Iterable[str]) -> set[str]` ([source](../../../../../../src/learnloop/teacher/delayed.py), line 100)
- `measures_facet(vault: Any, item: Any, facets: set[str]) -> bool` ([source](../../../../../../src/learnloop/teacher/delayed.py), line 111) — Whether a criterion of the item's rubric measures one of ``facets`` (its targets, else the item's declared facets: KM §9.3's "a criterion that visibly exercises it").
- `presentation(item: Any) -> str | None` ([source](../../../../../../src/learnloop/teacher/delayed.py), line 132)
- `pick(vault: Any, repository: Any, items: Sequence[Any], *, seed_key: str='') -> Any | None` ([source](../../../../../../src/learnloop/teacher/delayed.py), line 138) — The candidate pitched nearest the band's middle (the house prior); module docstring.
- `retention_seed_key(lesson_id: str, learning_object_id: str, node_id: str | None=None) -> str` ([source](../../../../../../src/learnloop/teacher/delayed.py), line 144) — The retention check's draw: its commit and the lesson forecast about it share it (§12.2).
- `node_seed(vault: Any, node_id: Any) -> str | None` ([source](../../../../../../src/learnloop/teacher/delayed.py), line 153) — The node's identity in its retention seed from the corrections' tag (mvp-0.73); None below it.
- `retention_picks(vault: Any, repository: Any, *, lesson_id: str, nodes: Sequence[Mapping[str, Any]], exclude: Iterable[str], withheld: Any, attempted: set[str], revealed: set[str], excluded_lineage: set[str], fixed: Mapping[str, str | None] | None=None) -> list[tuple[Mapping[str, Any], str, Any | None, dict[str, Any]]]` ([source](../../../../../../src/learnloop/teacher/delayed.py), line 161) — Each landed node's retention pick, in landing order: ``(node, lo, item or None, pick receipt)``.
- `reserved_check_items(vault: Any, repository: Any, *, at: str | None=None) -> frozenset[str]` ([source](../../../../../../src/learnloop/teacher/delayed.py), line 200) — Teacher v2 TE8a: the shared reservation (``delayed_checks.reserved_items``): every item an unanswered lesson check is committed on, which the allocation, the forecast's reference, availability and the dry minutes all leave out.
- `held_item(entry: Mapping[str, Any]) -> str | None` ([source](../../../../../../src/learnloop/teacher/delayed.py), line 210) — Teacher v2 TE8a: the vault item a retention entry a partial receipt committed holds in the lesson's allocation: its committed item, or for a generated check the vault pick its draw recorded (none when it had none).
- `commit_checks(vault: Any, repository: Any, *, lesson_id: str, landed: Sequence[Mapping[str, Any]], goal_learning_object_ids: Sequence[str], lesson_items_by_lo: Mapping[str, Sequence[str]], shown_items: Iterable[str], taught_learning_objects: Sequence[str]=(), forecast_items: Mapping[str, str] | None=None, draw_for: Callable[[str, Any | None], Mapping[str, Any]] | None=None, clock: Clock | None=None, fixed: Mapping[str, Mapping[str, Any]] | None=None, dated_from: str | None=None, with_transfer: bool=True) -> tuple[list[dict[str, Any]], list[str]]` ([source](../../../../../../src/learnloop/teacher/delayed.py), line 220) — Commit one retention check per landed node with an LO and one transfer check; returns ``(delayed_checks, warnings)`` for the receipt.

### Module constants

- `PURPOSES` ([src/learnloop/teacher/delayed.py](../../../../../../src/learnloop/teacher/delayed.py), line 56)
- `GENERATED_SLOT` ([src/learnloop/teacher/delayed.py](../../../../../../src/learnloop/teacher/delayed.py), line 58)
- `VAULT_ITEM_GONE` ([src/learnloop/teacher/delayed.py](../../../../../../src/learnloop/teacher/delayed.py), line 60)
- `DEPTH_PRESET` ([src/learnloop/teacher/delayed.py](../../../../../../src/learnloop/teacher/delayed.py), line 61)
- `VIA` ([src/learnloop/teacher/delayed.py](../../../../../../src/learnloop/teacher/delayed.py), line 62)

### Explicit exports

`__all__` declares:

- `PICK_VERSION`
- `PURPOSES`
- `candidates`
- `commit_checks`
- `due_days`
- `held_item`
- `lineage`
- `measures_facet`
- `pick`
- `node_seed`
- `pick_with_receipt`
- `presentation`
- `retention_picks`
- `retention_seed_key`
- `shown_vault_items`
- `taught_facets`

## Internal implementation anchors

- `_bigrams(text: str) -> set[tuple[str, str]]` ([source](../../../../../../src/learnloop/teacher/delayed.py), line 65)

## Who imports or calls it

> [!note] Static evidence boundary
> “Calls” below means a direct call through a statically imported name that the AST can resolve. Registry, entry-point, reflection, and string-based dispatch can add runtime consumers.

- [[Reference/Modules/learnloop/followup_run/lesson_delayed|learnloop.followup_run.lesson_delayed]] — imports `taught_facets`; statically calls `taught_facets`
- [[Reference/Modules/learnloop/teacher/checks|learnloop.teacher.checks]] — imports `module`; statically calls `_attempted`, `_revealed`, `candidates`, `due_days`, `lineage`, `node_seed`, `pick`, `reserved_check_items`, `retention_picks`, `retention_seed_key`
- [[Reference/Modules/learnloop/teacher/delayed_generated|learnloop.teacher.delayed_generated]] — imports `DEPTH_PRESET`, `VIA`, `question_overlap`; statically calls `question_overlap`
- [[Reference/Modules/learnloop/teacher/displays|learnloop.teacher.displays]] — imports `module`; statically calls `shown_vault_items`
- [[Reference/Modules/learnloop/teacher/service|learnloop.teacher.service]] — imports `module`; statically calls `commit_checks`, `held_item`, `shown_vault_items`

## Dependencies

### LearnLoop dependencies

- [[Reference/Modules/learnloop/algorithm_versions|learnloop.algorithm_versions]] — imports `forecast_scoring_fixed`; calls `forecast_scoring_fixed`
- [[Reference/Modules/learnloop/attempts/grading|learnloop.attempts.grading]] — imports `resolved_rubric`; calls `resolved_rubric`
- [[Reference/Modules/learnloop/clock|learnloop.clock]] — imports `Clock`, `parse_utc`, `utc_now_iso`; calls `parse_utc`, `utc_now_iso`
- [[Reference/Modules/learnloop/curriculum/commitments|learnloop.curriculum.commitments]] — imports `module`; calls `create_commitment`
- [[Reference/Modules/learnloop/delayed_checks|learnloop.delayed_checks]] — imports `PICK_VERSION`, `attempted_items`, `candidates`, `due_days`, `lineage`, `pick_with_receipt`, `reserved_items`, `revealed_items`; calls `attempted_items`, `candidates`, `due_days`, `lineage`, `pick_with_receipt`, `reserved_items`, `revealed_items`
- [[Reference/Modules/learnloop/learner_protection|learnloop.learner_protection]] — imports `withheld_items`; calls `withheld_items`
- [[Reference/Modules/learnloop/serve_eligibility|learnloop.serve_eligibility]] — imports `AUTO_PRIME_REVEAL_THRESHOLD`
- [[Reference/Modules/learnloop/teacher/brief|learnloop.teacher.brief]] — imports `downstream_learning_objects`; calls `downstream_learning_objects`
- [[Reference/Modules/learnloop/vault/models|learnloop.vault.models]] — imports `learning_object_facet_union`; calls `learning_object_facet_union`

### Platform and third-party dependencies

- Standard library: `__future__`, `collections`, `datetime`, `re`, `typing`
- Third party: none imported directly

## Larger workflow participation

Use this module in context through:

- [[Initialize a Vault]]
- [[Start a Learning Cycle]]

Static participation evidence comes from [[Reference/Modules/learnloop/followup_run/lesson_delayed|learnloop.followup_run.lesson_delayed]], [[Reference/Modules/learnloop/teacher/checks|learnloop.teacher.checks]], [[Reference/Modules/learnloop/teacher/delayed_generated|learnloop.teacher.delayed_generated]], [[Reference/Modules/learnloop/teacher/displays|learnloop.teacher.displays]], [[Reference/Modules/learnloop/teacher/service|learnloop.teacher.service]].

The workflow notes own end-to-end sequencing; this reference owns only the module-level source map, contracts, and change surface.

## Tests that define behavior

- [tests/test_data_capture_a6_delayed_pick.py](../../../../../../tests/test_data_capture_a6_delayed_pick.py) — direct import
  - `test_a_near_tie_is_no_tie`
  - `test_a_retention_forecasts_item_answered_before_commitment_is_marked_on_the_commitment`
  - `test_an_exact_tie_is_a_logged_uniform_draw_with_probability_one_over_n`
  - `test_commit_checks_carry_the_delayed_check_receipt_fields`
  - `test_each_landed_nodes_retention_forecast_targets_the_item_it_is_committed`
  - `test_from_the_label_retirement_an_los_items_tie_and_the_pick_draws`
  - `test_the_lessons_forecast_reference_is_the_item_the_check_would_commit`
  - `test_the_pick_is_the_item_nearest_the_band_not_the_smallest_id`
  - `test_two_landed_nodes_on_one_lo_draw_their_checks_from_their_own_seeds`
- [tests/test_difficulty_kinds_apart.py](../../../../../../tests/test_difficulty_kinds_apart.py) — direct import
- [tests/test_lesson_steps_ls5.py](../../../../../../tests/test_lesson_steps_ls5.py) — direct import
  - `test_ls5_6_each_teacher_answers_guards_and_reveal_rows_read_one_view_refreshed_after_it_returned`
- [tests/test_teacher_te1_review_fixes.py](../../../../../../tests/test_teacher_te1_review_fixes.py) — direct import
  - `test_f8_a_downstream_edge_alone_is_not_transfer`
  - `test_f8_a_downstream_item_whose_rubric_measures_a_taught_facet_is_transfer`
- [tests/test_teacher_te5_compaction.py](../../../../../../tests/test_teacher_te5_compaction.py) — direct import
- [tests/test_teacher_te6_job_handoffs.py](../../../../../../tests/test_teacher_te6_job_handoffs.py) — direct import
  - `test_a_vault_draw_whose_item_is_gone_keeps_its_assignment_and_records_the_realized_source`
- [tests/test_teacher_te8a_boundaries.py](../../../../../../tests/test_teacher_te8a_boundaries.py) — direct import
  - `test_a_held_item_is_out_of_a_new_nodes_pick_even_when_its_node_is_not_among_the_nodes`

## Modification guidance

- Make changes here when the responsibility remains delayed within learnloop.teacher; otherwise move the behavior to its owning boundary.
- Run the directly importing tests below, then the architecture/import-linter checks when imports or public ownership change.
- Treat `__all__` as an intentional compatibility surface and update consumers and documentation when it changes.

### Regeneration and review checklist

1. Modify [src/learnloop/teacher/delayed.py](../../../../../../src/learnloop/teacher/delayed.py) and its owning tests.
2. Regenerate [[Module Catalog]] so imports, symbols, source provenance, and test anchors remain current.
3. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_validate.py`.
4. If ownership or workflow behavior changed, update the linked canonical concept or workflow note—not a duplicate explanation here.
