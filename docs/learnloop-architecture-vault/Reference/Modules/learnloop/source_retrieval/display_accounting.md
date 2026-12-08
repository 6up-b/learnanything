---
title: "learnloop.source_retrieval.display_accounting"
type: "module-reference"
status: "current"
refactor_status: "ACTIVE"
version: "1.0.0"
source_path: "src/learnloop/source_retrieval/display_accounting.py"
source_paths:
  - "src/learnloop/source_retrieval/display_accounting.py"
generated: true
generated_at: "2026-11-02"
package: "learnloop.source_retrieval"
layer: "domain"
concepts:
  - "Architecture Overview"
workflows:
  - "Initialize a Vault"
  - "Start a Learning Cycle"
aliases:
  - "learnloop.source_retrieval.display_accounting module"
  - "src/learnloop/source_retrieval/display_accounting.py"
tags:
  - "docs/module"
  - "architecture/reference"
  - "refactor/active"
  - "layer/domain"
  - "package/learnloop-source-retrieval"
---

# `learnloop.source_retrieval.display_accounting`

> [!info] Generated source reference
> Facts in this note are generated from the Python AST and repository tests, at the commit in [[Reference/_generated|Generated Reference Provenance]]. Purpose and change guidance are conservative inferences from those facts. Regenerate with `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_generate.py`; do not hand-edit generated sections.

Up: [[Reference/Modules/learnloop/source_retrieval/_package|learnloop.source_retrieval]] · Root: [[Module Catalog]] · Jump to [[#Public API|API]], [[#Who imports or calls it|callers]], [[#Tests that define behavior|tests]], or [[#Modification guidance|change guidance]].

## Why this module exists

`learnloop.source_retrieval.display_accounting` exists within [[Reference/Modules/learnloop/source_retrieval/_package|learnloop.source_retrieval]] to own the behavior summarized by its module contract: Accounting for text and passages displayed by tutoring and source retrieval.

The authoritative system-level explanation remains in [[Architecture Overview]]; this note records where this source module participates rather than restating those concepts.

^module-purpose

## Source facts

| Fact | Value |
|---|---|
| Source | [src/learnloop/source_retrieval/display_accounting.py](../../../../../../src/learnloop/source_retrieval/display_accounting.py) |
| Source lines | 182 |
| Owning package | [[Reference/Modules/learnloop/source_retrieval/_package|learnloop.source_retrieval]] |
| Architecture layer | `domain` |
| Refactor status | `ACTIVE` |

## Public API

- `record_comparison(vault: LoadedVault, repository: Repository, caller: CallerContext, result: Any, *, clock: Clock | None) -> None` ([source](../../../../../../src/learnloop/source_retrieval/display_accounting.py), line 19) — A ``post_attempt`` comparison that returns the item's own passage is a full reveal of it, whichever way it returned: a fresh comparison, a reused stored one, one book only (``too_few_sources``), or a route skipped or down with the passages listed.
- `record_retrieval(repository: Repository, item: PracticeItem, hits: Sequence[Mapping[str, Any]], *, leaks_expected: Callable[[str, Any], bool], clock: Clock | None) -> str | None` ([source](../../../../../../src/learnloop/source_retrieval/display_accounting.py), line 44) — A ``post_attempt`` display of the item's own passages or solutions is a reveal: the family is treated as revealed afterwards (§5.1, §5.4 rule 2).
- `record_shown_spans(repository: Repository, keys: Sequence[str], *, context: str, entity_type: str, entity_id: str, source_versions: Mapping[str, Any] | None=None, clock: Clock | None=None, exposure_fields: Mapping[str, Any] | None=None) -> list[str]` ([source](../../../../../../src/learnloop/source_retrieval/display_accounting.py), line 60) — One ``source_exposure_events`` row per span whose text became visible.
- `record_tutor_display(repository: Any, item: Any, *, leak_overlap: float, episode: str | None, context: str, event_id: str, attempt_id: str | None, bound_item: Any, citations: Sequence[Mapping[str, Any]], reader_view: Any, source_span_provider: Any, measure_citations: Callable[..., float], measure_span: Callable[[str, Any], float], clock: Clock | None) -> None` ([source](../../../../../../src/learnloop/source_retrieval/display_accounting.py), line 101) — Record the answer and the displayed chips/excerpt with their existing separate amounts.
- `record_lesson_display(repository: Any, items: Sequence[Any], message: str, passages: Sequence[str], *, basis: str, measure_answer: Callable[[str, Any], float], measure_span: Callable[[str, Any], float], clock: Clock | None, attempt_id: str | None=None) -> set[str]` ([source](../../../../../../src/learnloop/source_retrieval/display_accounting.py), line 158) — Strict writes stay inside the accepted lesson turn's transaction; a failure rolls it back.

## Internal implementation anchors

No private top-level function or class definition is declared in this file.

## Who imports or calls it

> [!note] Static evidence boundary
> “Calls” below means a direct call through a statically imported name that the AST can resolve. Registry, entry-point, reflection, and string-based dispatch can add runtime consumers.

- [[Reference/Modules/learnloop/instructional/interventions|learnloop.instructional.interventions]] — imports `record_shown_spans`; statically calls `record_shown_spans`
- [[Reference/Modules/learnloop/source_retrieval/compare|learnloop.source_retrieval.compare]] — imports `record_comparison`; statically calls `record_comparison`
- [[Reference/Modules/learnloop/source_retrieval/find_sources|learnloop.source_retrieval.find_sources]] — imports `record_retrieval`; statically calls `record_retrieval`
- [[Reference/Modules/learnloop/teacher/service|learnloop.teacher.service]] — imports `record_lesson_display`; statically calls `record_lesson_display`
- [[Reference/Modules/learnloop/tutor/tutor_qa|learnloop.tutor.tutor_qa]] — imports `record_tutor_display`; statically calls `record_tutor_display`

## Dependencies

### LearnLoop dependencies

- [[Reference/Modules/learnloop/attempts/reveal_ledger|learnloop.attempts.reveal_ledger]] — imports `record_reveal`, `record_reveal_strict`; calls `record_reveal_strict`
- [[Reference/Modules/learnloop/clock|learnloop.clock]] — imports `Clock`
- [[Reference/Modules/learnloop/db/connection|learnloop.db.connection]] — imports `connect`; calls `connect`
- [[Reference/Modules/learnloop/db/repositories|learnloop.db.repositories]] — imports `Repository`
- [[Reference/Modules/learnloop/db/stores/source_block_fts|learnloop.db.stores.source_block_fts]] — imports `blocks_by_key`; calls `blocks_by_key`
- [[Reference/Modules/learnloop/ingest/locators|learnloop.ingest.locators]] — imports `format_block_span`; calls `format_block_span`
- [[Reference/Modules/learnloop/source_retrieval/corpus|learnloop.source_retrieval.corpus]] — imports `item_exclusions`; calls `item_exclusions`
- [[Reference/Modules/learnloop/source_retrieval/policy|learnloop.source_retrieval.policy]] — imports `CallerContext`
- [[Reference/Modules/learnloop/vault/models|learnloop.vault.models]] — imports `LoadedVault`, `PracticeItem`

### Platform and third-party dependencies

- Standard library: `__future__`, `contextlib`, `typing`
- Third party: none imported directly

## Larger workflow participation

Use this module in context through:

- [[Initialize a Vault]]
- [[Start a Learning Cycle]]

Static participation evidence comes from [[Reference/Modules/learnloop/instructional/interventions|learnloop.instructional.interventions]], [[Reference/Modules/learnloop/source_retrieval/compare|learnloop.source_retrieval.compare]], [[Reference/Modules/learnloop/source_retrieval/find_sources|learnloop.source_retrieval.find_sources]], [[Reference/Modules/learnloop/teacher/service|learnloop.teacher.service]], [[Reference/Modules/learnloop/tutor/tutor_qa|learnloop.tutor.tutor_qa]].

The workflow notes own end-to-end sequencing; this reference owns only the module-level source map, contracts, and change surface.

## Tests that define behavior

No test imports this module directly. These tests exercise a direct production consumer:

- [tests/display_accounting_helpers.py](../../../../../../tests/display_accounting_helpers.py) — imports consumer [[Reference/Modules/learnloop/instructional/interventions|learnloop.instructional.interventions]]
- [tests/own_disclosure_helpers.py](../../../../../../tests/own_disclosure_helpers.py) — imports consumer [[Reference/Modules/learnloop/instructional/interventions|learnloop.instructional.interventions]]
- [tests/test_coldness_receipt.py](../../../../../../tests/test_coldness_receipt.py) — imports consumer [[Reference/Modules/learnloop/instructional/interventions|learnloop.instructional.interventions]]
- [tests/test_intervention_outcomes_replayer.py](../../../../../../tests/test_intervention_outcomes_replayer.py) — imports consumer [[Reference/Modules/learnloop/instructional/interventions|learnloop.instructional.interventions]]
- [tests/test_library_exercises.py](../../../../../../tests/test_library_exercises.py) — imports consumer [[Reference/Modules/learnloop/instructional/interventions|learnloop.instructional.interventions]]
- [tests/test_retrieval_interventions_write_points.py](../../../../../../tests/test_retrieval_interventions_write_points.py) — imports consumer [[Reference/Modules/learnloop/instructional/interventions|learnloop.instructional.interventions]]
- [tests/test_sources_outcomes_report.py](../../../../../../tests/test_sources_outcomes_report.py) — imports consumer [[Reference/Modules/learnloop/instructional/interventions|learnloop.instructional.interventions]]
- [tests/test_valuation_calibration_fields.py](../../../../../../tests/test_valuation_calibration_fields.py) — imports consumer [[Reference/Modules/learnloop/instructional/interventions|learnloop.instructional.interventions]]
- [tests/compare_contract_helpers.py](../../../../../../tests/compare_contract_helpers.py) — imports consumer [[Reference/Modules/learnloop/source_retrieval/compare|learnloop.source_retrieval.compare]]
- [tests/protection_remaining_helpers.py](../../../../../../tests/protection_remaining_helpers.py) — imports consumer [[Reference/Modules/learnloop/source_retrieval/compare|learnloop.source_retrieval.compare]]
- [tests/reader_ca3_codex_review_helpers.py](../../../../../../tests/reader_ca3_codex_review_helpers.py) — imports consumer [[Reference/Modules/learnloop/source_retrieval/compare|learnloop.source_retrieval.compare]]
- [tests/source_service_fakes.py](../../../../../../tests/source_service_fakes.py) — imports consumer [[Reference/Modules/learnloop/source_retrieval/compare|learnloop.source_retrieval.compare]]

## Modification guidance

- Make changes here when the responsibility remains display accounting within learnloop.source_retrieval; otherwise move the behavior to its owning boundary.
- Run the directly importing tests below, then the architecture/import-linter checks when imports or public ownership change.

### Regeneration and review checklist

1. Modify [src/learnloop/source_retrieval/display_accounting.py](../../../../../../src/learnloop/source_retrieval/display_accounting.py) and its owning tests.
2. Regenerate [[Module Catalog]] so imports, symbols, source provenance, and test anchors remain current.
3. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_validate.py`.
4. If ownership or workflow behavior changed, update the linked canonical concept or workflow note—not a duplicate explanation here.
