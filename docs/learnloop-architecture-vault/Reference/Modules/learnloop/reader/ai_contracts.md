---
title: "learnloop.reader.ai_contracts"
type: "module-reference"
status: "current"
refactor_status: "ACTIVE"
version: "1.0.0"
source_path: "src/learnloop/reader/ai_contracts.py"
source_paths:
  - "src/learnloop/reader/ai_contracts.py"
generated: true
generated_at: "2026-11-02"
package: "learnloop.reader"
layer: "domain"
concepts:
  - "Learning System"
workflows:
  - "Reader to Practice Workflow"
aliases:
  - "learnloop.reader.ai_contracts module"
  - "src/learnloop/reader/ai_contracts.py"
tags:
  - "docs/module"
  - "architecture/reference"
  - "refactor/active"
  - "layer/domain"
  - "package/learnloop-reader"
---

# `learnloop.reader.ai_contracts`

> [!info] Generated source reference
> Facts in this note are generated from the Python AST and repository tests, at the commit in [[Reference/_generated|Generated Reference Provenance]]. Purpose and change guidance are conservative inferences from those facts. Regenerate with `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_generate.py`; do not hand-edit generated sections.

Up: [[Reference/Modules/learnloop/reader/_package|learnloop.reader]] · Root: [[Module Catalog]] · Jump to [[#Public API|API]], [[#Who imports or calls it|callers]], [[#Tests that define behavior|tests]], or [[#Modification guidance|change guidance]].

## Why this module exists

`learnloop.reader.ai_contracts` exists within [[Reference/Modules/learnloop/reader/_package|learnloop.reader]] to own the behavior summarized by its module contract: Structured AI contracts owned by reader producers.

The authoritative system-level explanation remains in [[Learning System]]; this note records where this source module participates rather than restating those concepts.

^module-purpose

## Source facts

| Fact | Value |
|---|---|
| Source | [src/learnloop/reader/ai_contracts.py](../../../../../../src/learnloop/reader/ai_contracts.py) |
| Source lines | 232 |
| Owning package | [[Reference/Modules/learnloop/reader/_package|learnloop.reader]] |
| Architecture layer | `domain` |
| Refactor status | `ACTIVE` |

## Public API

- `class ReaderPresetSynthesisContext` ([source](../../../../../../src/learnloop/reader/ai_contracts.py), line 14)
- `class ReadingQuickCheckContext` ([source](../../../../../../src/learnloop/reader/ai_contracts.py), line 26)
- `class ReaderPresetSynthesis(WireModel)` ([source](../../../../../../src/learnloop/reader/ai_contracts.py), line 31)
- `class ReadingQuickCheck(WireModel)` ([source](../../../../../../src/learnloop/reader/ai_contracts.py), line 36)
- `reading_passage_check_prompt(context: ReadingQuickCheckContext) -> str` ([source](../../../../../../src/learnloop/reader/ai_contracts.py), line 135)
- `reader_preset_synthesis_prompt(context: ReaderPresetSynthesisContext) -> str` ([source](../../../../../../src/learnloop/reader/ai_contracts.py), line 143)
- `reading_quick_check_prompt(context: ReadingQuickCheckContext) -> str` ([source](../../../../../../src/learnloop/reader/ai_contracts.py), line 151)
- `class ReadingActiveContext` ([source](../../../../../../src/learnloop/reader/ai_contracts.py), line 167)
- `class ReadingActiveCheck(WireModel)` ([source](../../../../../../src/learnloop/reader/ai_contracts.py), line 173)
- `reading_active_prompt(context: ReadingActiveContext) -> str` ([source](../../../../../../src/learnloop/reader/ai_contracts.py), line 227)

### Module constants

- `READER_PRESET_SYNTHESIS_PROMPT_VERSION` ([src/learnloop/reader/ai_contracts.py](../../../../../../src/learnloop/reader/ai_contracts.py), line 42)
- `READING_QUICK_CHECK_PROMPT_VERSION` ([src/learnloop/reader/ai_contracts.py](../../../../../../src/learnloop/reader/ai_contracts.py), line 43)
- `READER_PRESET_SYNTHESIS_PROMPT` ([src/learnloop/reader/ai_contracts.py](../../../../../../src/learnloop/reader/ai_contracts.py), line 45)
- `READING_QUICK_CHECK_PROMPT` ([src/learnloop/reader/ai_contracts.py](../../../../../../src/learnloop/reader/ai_contracts.py), line 80)
- `READING_PASSAGE_CHECK_PROMPT_VERSION` ([src/learnloop/reader/ai_contracts.py](../../../../../../src/learnloop/reader/ai_contracts.py), line 106)
- `READING_PASSAGE_CHECK_PROMPT` ([src/learnloop/reader/ai_contracts.py](../../../../../../src/learnloop/reader/ai_contracts.py), line 108)
- `READING_ACTIVE_PROMPT_VERSION` ([src/learnloop/reader/ai_contracts.py](../../../../../../src/learnloop/reader/ai_contracts.py), line 162)
- `ACTIVE_QUESTION_STYLES` ([src/learnloop/reader/ai_contracts.py](../../../../../../src/learnloop/reader/ai_contracts.py), line 163)
- `READING_ACTIVE_PROMPT` ([src/learnloop/reader/ai_contracts.py](../../../../../../src/learnloop/reader/ai_contracts.py), line 185)

## Internal implementation anchors

No private top-level function or class definition is declared in this file.

## Who imports or calls it

> [!note] Static evidence boundary
> “Calls” below means a direct call through a statically imported name that the AST can resolve. Registry, entry-point, reflection, and string-based dispatch can add runtime consumers.

- [[Reference/Modules/learnloop/reader/reader_quick_check|learnloop.reader.reader_quick_check]] — imports `ACTIVE_QUESTION_STYLES`, `READING_ACTIVE_PROMPT_VERSION`, `READING_PASSAGE_CHECK_PROMPT_VERSION`, `READING_QUICK_CHECK_PROMPT_VERSION`, `ReadingActiveCheck`, `ReadingActiveContext`, `ReadingQuickCheck`, `ReadingQuickCheckContext`, `reading_active_prompt`, `reading_passage_check_prompt`, `reading_quick_check_prompt`; statically calls `ReadingActiveContext`, `ReadingQuickCheckContext`, `reading_active_prompt`, `reading_passage_check_prompt`, `reading_quick_check_prompt`
- [[Reference/Modules/learnloop/reader/reader_requests|learnloop.reader.reader_requests]] — imports `ReaderPresetSynthesis`, `ReaderPresetSynthesisContext`, `reader_preset_synthesis_prompt`; statically calls `ReaderPresetSynthesisContext`, `reader_preset_synthesis_prompt`

## Dependencies

### LearnLoop dependencies

- [[Reference/Modules/learnloop/ai/schemas|learnloop.ai.schemas]] — imports `WireModel`
- [[Reference/Modules/learnloop/ai/transport|learnloop.ai.transport]] — imports `render_structured_prompt`; calls `render_structured_prompt`

### Platform and third-party dependencies

- Standard library: `__future__`, `dataclasses`
- Third party: `pydantic`

## Larger workflow participation

Use this module in context through:

- [[Reader to Practice Workflow]]

Static participation evidence comes from [[Reference/Modules/learnloop/reader/reader_quick_check|learnloop.reader.reader_quick_check]], [[Reference/Modules/learnloop/reader/reader_requests|learnloop.reader.reader_requests]].

The workflow notes own end-to-end sequencing; this reference owns only the module-level source map, contracts, and change surface.

## Tests that define behavior

- [tests/reader_active_reading_helpers.py](../../../../../../tests/reader_active_reading_helpers.py) — direct import
- [tests/reader_passage_check_helpers.py](../../../../../../tests/reader_passage_check_helpers.py) — direct import
- [tests/reader_reconnect_helpers.py](../../../../../../tests/reader_reconnect_helpers.py) — direct import
- [tests/reader_reconstruct_helpers.py](../../../../../../tests/reader_reconstruct_helpers.py) — direct import
- [tests/reader_requests_helpers.py](../../../../../../tests/reader_requests_helpers.py) — direct import
- [tests/structured_ai.py](../../../../../../tests/structured_ai.py) — direct import
- [tests/test_codex_output_schema.py](../../../../../../tests/test_codex_output_schema.py) — direct import
- [tests/test_generated_content_contracts.py](../../../../../../tests/test_generated_content_contracts.py) — direct import
  - `test_active_why_step_corrects_missing_answer`
  - `test_cancellation_before_reask_sends_nothing_more`
  - `test_passage_check_corrects_bad_content_before_save`
  - `test_passage_daily_limit_counts_rejected_answers`
  - `test_passage_truncation_and_contract_share_existing_two_call_cap`
  - `test_selection_corrects_blank_question_but_keeps_source_owned_key`
- [tests/test_openai_chat_client.py](../../../../../../tests/test_openai_chat_client.py) — direct import
- [tests/test_reader_active_reading.py](../../../../../../tests/test_reader_active_reading.py) — direct import
  - `test_a_reconstruction_expects_the_selected_derivation`
  - `test_a_why_step_answer_is_the_books_only_when_its_quote_is_found`
  - `test_section_quick_checks_are_byte_identical`
  - `test_the_selection_reuse_key_holds`
- [tests/test_reader_formative_texts.py](../../../../../../tests/test_reader_formative_texts.py) — direct import
- [tests/test_reader_quick_check.py](../../../../../../tests/test_reader_quick_check.py) — direct import
  - `test_author_quick_check_rejects_invented_spans`
- [tests/test_structured_transport_parity.py](../../../../../../tests/test_structured_transport_parity.py) — direct import

## Modification guidance

- Change feature context, prompt assembly, result models, and operation purposes here; keep provider mechanics in `learnloop.ai`.
- Run the directly importing tests below, then the architecture/import-linter checks when imports or public ownership change.

### Regeneration and review checklist

1. Modify [src/learnloop/reader/ai_contracts.py](../../../../../../src/learnloop/reader/ai_contracts.py) and its owning tests.
2. Regenerate [[Module Catalog]] so imports, symbols, source provenance, and test anchors remain current.
3. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_validate.py`.
4. If ownership or workflow behavior changed, update the linked canonical concept or workflow note—not a duplicate explanation here.
