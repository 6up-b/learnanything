---
title: "learnloop.ai.input_capture"
type: "module-reference"
status: "current"
refactor_status: "ACTIVE"
version: "1.0.0"
source_path: "src/learnloop/ai/input_capture.py"
source_paths:
  - "src/learnloop/ai/input_capture.py"
generated: true
generated_at: "2026-11-02"
package: "learnloop.ai"
layer: "infrastructure"
concepts:
  - "AI Architecture"
  - "Architecture Overview"
workflows:
  - "Configure AI Providers"
  - "Process Model Output"
aliases:
  - "learnloop.ai.input_capture module"
  - "src/learnloop/ai/input_capture.py"
tags:
  - "docs/module"
  - "architecture/reference"
  - "refactor/active"
  - "layer/infrastructure"
  - "package/learnloop-ai"
---

# `learnloop.ai.input_capture`

> [!info] Generated source reference
> Facts in this note are generated from the Python AST and repository tests, at the commit in [[Reference/_generated|Generated Reference Provenance]]. Purpose and change guidance are conservative inferences from those facts. Regenerate with `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_generate.py`; do not hand-edit generated sections.

Up: [[Reference/Modules/learnloop/ai/_package|learnloop.ai]] · Root: [[Module Catalog]] · Jump to [[#Public API|API]], [[#Who imports or calls it|callers]], [[#Tests that define behavior|tests]], or [[#Modification guidance|change guidance]].

## Why this module exists

`learnloop.ai.input_capture` exists within [[Reference/Modules/learnloop/ai/_package|learnloop.ai]] to own the behavior summarized by its module contract: Render and freeze one request from fragments carrying their read identities.

The authoritative system-level explanation remains in [[AI Architecture]], [[Architecture Overview]]; this note records where this source module participates rather than restating those concepts.

^module-purpose

## Source facts

| Fact | Value |
|---|---|
| Source | [src/learnloop/ai/input_capture.py](../../../../../../src/learnloop/ai/input_capture.py) |
| Source lines | 261 |
| Owning package | [[Reference/Modules/learnloop/ai/_package|learnloop.ai]] |
| Architecture layer | `infrastructure` |
| Refactor status | `ACTIVE` |

## Public API

- `enabled(vault: Any) -> bool` ([source](../../../../../../src/learnloop/ai/input_capture.py), line 20) — The vault is at the capture tag or later.
- `class Fragment` ([source](../../../../../../src/learnloop/ai/input_capture.py), line 29)
- `class NamedFragment(Fragment)` ([source](../../../../../../src/learnloop/ai/input_capture.py), line 42)
  - `__post_init__(self)` (line 47; internal)
- `class CapturedFragment(Fragment)` ([source](../../../../../../src/learnloop/ai/input_capture.py), line 53) — A copied input whose closure must never be expanded against newer heads.
- `class IdentityFragment(Fragment)` ([source](../../../../../../src/learnloop/ai/input_capture.py), line 60) — A newly published identity, not a request to read its prior text origins.
- `class CapturedContext` ([source](../../../../../../src/learnloop/ai/input_capture.py), line 65)
- `capture_context(repository: Any, *, owner_kind: str, owner_id: str, owner_revision: str, purpose: str, algorithm_version: str, builder_version: str, prompt_version: str, cutoff: Mapping[str, Any], read: Callable[[Any], tuple[Fragment, ...]], render: Callable[[tuple[str, ...]], str], owner_guard: Callable[[Any], None], recorded_at: str, parent_capture_id: str | None=None) -> CapturedContext` ([source](../../../../../../src/learnloop/ai/input_capture.py), line 70) — Freeze the selected fragments and wrapper bytes under the writer's lease.
- `class DispatchCapture` ([source](../../../../../../src/learnloop/ai/input_capture.py), line 230)
- `capture_requests(repository, prepared, *, owner_guard, recorded_at)` ([source](../../../../../../src/learnloop/ai/input_capture.py), line 235) — Capture transport envelopes and every correction without reopening old inputs.

## Internal implementation anchors

No private top-level function or class definition is declared in this file.

## Who imports or calls it

> [!note] Static evidence boundary
> “Calls” below means a direct call through a statically imported name that the AST can resolve. Registry, entry-point, reflection, and string-based dispatch can add runtime consumers.

- [[Reference/Modules/learnloop/attempts/input_capture|learnloop.attempts.input_capture]] — imports `CapturedFragment`, `Fragment`, `IdentityFragment`, `capture_context`, `capture_requests`, `module`; statically calls `CapturedFragment`, `Fragment`, `IdentityFragment`, `capture_context`, `capture_requests`, `enabled`
- [[Reference/Modules/learnloop/attempts/paid_grades|learnloop.attempts.paid_grades]] — imports `module`; statically calls `enabled`
- [[Reference/Modules/learnloop/cli/app|learnloop.cli.app]] — imports `enabled`; statically calls `enabled`
- [[Reference/Modules/learnloop/diagnosis/causal_attribution|learnloop.diagnosis.causal_attribution]] — imports `module`; statically calls `enabled`
- [[Reference/Modules/learnloop/diagnosis/copy_capture|learnloop.diagnosis.copy_capture]] — imports `CapturedFragment`, `Fragment`, `IdentityFragment`, `capture_context`, `module`; statically calls `CapturedFragment`, `Fragment`, `IdentityFragment`, `capture_context`, `enabled`
- [[Reference/Modules/learnloop/diagnosis/misconceptions|learnloop.diagnosis.misconceptions]] — imports `module`; statically calls `enabled`
- [[Reference/Modules/learnloop/diagnosis/offline_review/runner|learnloop.diagnosis.offline_review.runner]] — imports `module`; statically calls `enabled`
- [[Reference/Modules/learnloop/diagnosis/split/capture|learnloop.diagnosis.split.capture]] — imports `Fragment`, `NamedFragment`, `capture_context`; statically calls `Fragment`, `NamedFragment`, `capture_context`
- [[Reference/Modules/learnloop/diagnosis/split/diagnoser|learnloop.diagnosis.split.diagnoser]] — imports `capture_requests`; statically calls `capture_requests`
- [[Reference/Modules/learnloop/diagnosis/text_gaps/capture|learnloop.diagnosis.text_gaps.capture]] — imports `CapturedContext`, `Fragment`, `IdentityFragment`, `NamedFragment`, `capture_context`, `capture_requests`, `module`; statically calls `Fragment`, `IdentityFragment`, `NamedFragment`, `capture_context`, `capture_requests`, `enabled`
- [[Reference/Modules/learnloop/learner_context|learnloop.learner_context]] — imports `enabled`; statically calls `enabled`
- [[Reference/Modules/learnloop/ops/doctor|learnloop.ops.doctor]] — imports `enabled`; statically calls `enabled`

## Dependencies

### LearnLoop dependencies

- [[Reference/Modules/learnloop/ai/execution|learnloop.ai.execution]] — imports `capture_model_inputs`; calls `capture_model_inputs`
- [[Reference/Modules/learnloop/algorithm_versions|learnloop.algorithm_versions]] — imports `DIAGNOSIS_INPUT_CAPTURE_ALGORITHM_VERSION`, `successors_from`; calls `successors_from`
- [[Reference/Modules/learnloop/db/stores/input_captures|learnloop.db.stores.input_captures]] — imports `Capture`, `canonical`, `dependency_graph`, `digest`, `insert`, `pinned_payloads`, `require`, `resolve`; calls `canonical`, `dependency_graph`, `digest`, `insert`, `pinned_payloads`, `require`, `resolve`
- [[Reference/Modules/learnloop/db/stores/write_provenance|learnloop.db.stores.write_provenance]] — imports `WriteRecord`, `fold_topic_records`, `grading_marks`; calls `WriteRecord`, `fold_topic_records`, `grading_marks`

### Platform and third-party dependencies

- Standard library: `__future__`, `contextlib`, `dataclasses`, `json`, `typing`
- Third party: none imported directly

## Larger workflow participation

Use this module in context through:

- [[Configure AI Providers]]
- [[Process Model Output]]

Static participation evidence comes from [[Reference/Modules/learnloop/attempts/input_capture|learnloop.attempts.input_capture]], [[Reference/Modules/learnloop/attempts/paid_grades|learnloop.attempts.paid_grades]], [[Reference/Modules/learnloop/cli/app|learnloop.cli.app]], [[Reference/Modules/learnloop/diagnosis/causal_attribution|learnloop.diagnosis.causal_attribution]], [[Reference/Modules/learnloop/diagnosis/copy_capture|learnloop.diagnosis.copy_capture]] and 7 more.

The workflow notes own end-to-end sequencing; this reference owns only the module-level source map, contracts, and change surface.

## Tests that define behavior

- [tests/test_capture_transport.py](../../../../../../tests/test_capture_transport.py) — direct import
  - `test_capture_failure_prevents_physical_send`
  - `test_physical_and_corrected_requests_freeze_before_send`
  - `test_physical_envelope_includes_instructions_outside_input`
- [tests/test_gap_reader_capture.py](../../../../../../tests/test_gap_reader_capture.py) — direct import
  - `test_capture_failure_prevents_reader_dispatch`
- [tests/test_input_capture_context.py](../../../../../../tests/test_input_capture_context.py) — direct import
  - `test_authoritative_contract_is_retained_alongside_rendered_item`
  - `test_lease_loss_prevents_capture_and_dispatch`
  - `test_no_dependency_limit_or_payload_truncation`
  - `test_non_answer_dependencies_retain_each_shown_revision`
  - `test_pinned_source_and_question_revisions_are_not_discarded`
  - `test_prior_read_needs_every_dependency_stamp`
  - `test_safe_name_and_non_ascii_bytes_are_preserved`
  - `test_shown_name_is_checked_even_if_another_fragment_folded_the_topic`
  - `test_source_inventory_keeps_missing_spans_visible`
- [tests/test_input_capture_successor.py](../../../../../../tests/test_input_capture_successor.py) — direct import
  - `test_capture_gate_uses_the_real_successor`
- [tests/test_teach_back_paid_grade_recovery.py](../../../../../../tests/test_teach_back_paid_grade_recovery.py) — direct import
  - `test_a_retried_teach_back_finish_records_the_grade_its_first_finish_paid_for_at_its_own_moment`

## Modification guidance

- Change provider-neutral transport/routing policy here; do not move feature prompts or feature result models into the shared AI layer.
- Run the directly importing tests below, then the architecture/import-linter checks when imports or public ownership change.

### Regeneration and review checklist

1. Modify [src/learnloop/ai/input_capture.py](../../../../../../src/learnloop/ai/input_capture.py) and its owning tests.
2. Regenerate [[Module Catalog]] so imports, symbols, source provenance, and test anchors remain current.
3. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_validate.py`.
4. If ownership or workflow behavior changed, update the linked canonical concept or workflow note—not a duplicate explanation here.
