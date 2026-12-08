---
title: "learnloop.attempts.reveal_judgment"
type: "module-reference"
status: "current"
refactor_status: "ACTIVE"
version: "1.0.0"
source_path: "src/learnloop/attempts/reveal_judgment.py"
source_paths:
  - "src/learnloop/attempts/reveal_judgment.py"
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
  - "learnloop.attempts.reveal_judgment module"
  - "src/learnloop/attempts/reveal_judgment.py"
tags:
  - "docs/module"
  - "architecture/reference"
  - "refactor/active"
  - "layer/domain"
  - "package/learnloop-attempts"
---

# `learnloop.attempts.reveal_judgment`

> [!info] Generated source reference
> Facts in this note are generated from the Python AST and repository tests, at the commit in [[Reference/_generated|Generated Reference Provenance]]. Purpose and change guidance are conservative inferences from those facts. Regenerate with `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_generate.py`; do not hand-edit generated sections.

Up: [[Reference/Modules/learnloop/attempts/_package|learnloop.attempts]] · Root: [[Module Catalog]] · Jump to [[#Public API|API]], [[#Who imports or calls it|callers]], [[#Tests that define behavior|tests]], or [[#Modification guidance|change guidance]].

## Why this module exists

`learnloop.attempts.reveal_judgment` exists within [[Reference/Modules/learnloop/attempts/_package|learnloop.attempts]] to own the behavior summarized by its module contract: The answer-reveal judgment: did help the learner was shown give away part of the answer?

The authoritative system-level explanation remains in [[Learning System]]; this note records where this source module participates rather than restating those concepts.

^module-purpose

## Source facts

| Fact | Value |
|---|---|
| Source | [src/learnloop/attempts/reveal_judgment.py](../../../../../../src/learnloop/attempts/reveal_judgment.py) |
| Source lines | 286 |
| Owning package | [[Reference/Modules/learnloop/attempts/_package|learnloop.attempts]] |
| Architecture layer | `domain` |
| Refactor status | `ACTIVE` |

## Public API

- `class JudgmentInput` ([source](../../../../../../src/learnloop/attempts/reveal_judgment.py), line 73) — What one judgment reads.
- `class Judgment` ([source](../../../../../../src/learnloop/attempts/reveal_judgment.py), line 86) — A judgment's outcome: ``criteria`` hold ``{criterion_id, revealed, quote, start, end}`` when ``ok``.
- `class InvalidJudgment(ValueError)` ([source](../../../../../../src/learnloop/attempts/reveal_judgment.py), line 101) — The response broke the request's contract.
- `passages(shown: str) -> list[str]` ([source](../../../../../../src/learnloop/attempts/reveal_judgment.py), line 105) — The passages a quote is chosen among: the whole shown text first, then its sentences and lines, once each.
- `request(judged: JudgmentInput) -> tuple[dict[str, Any], dict[str, ChoiceQuestion], dict[str, dict[str, Any]]]` ([source](../../../../../../src/learnloop/attempts/reveal_judgment.py), line 112) — The Decider request's state, its questions and how each option decodes.
- `input_hash(judged: JudgmentInput) -> str` ([source](../../../../../../src/learnloop/attempts/reveal_judgment.py), line 138) — The judged input's identity: the request it sends, under its question set (an input no request can carry, with no rubric or more criteria than a request takes, by its fields).
- `decode(judged: JudgmentInput, result: Any, questions: Mapping[str, ChoiceQuestion], decoding: Mapping[str, Mapping[str, Any]]) -> tuple[bool, list[dict[str, Any]], dict[str, dict[str, Any]]]` ([source](../../../../../../src/learnloop/attempts/reveal_judgment.py), line 150) — ``(gave_away, criteria, answers)`` from a response, or :class:`InvalidJudgment`.
- `class StartReceiptUnstored(RuntimeError)` ([source](../../../../../../src/learnloop/attempts/reveal_judgment.py), line 182) — A call's start receipt could not be stored, so the request is not sent: the display's call budget counts these receipts, and a call sent without one would go uncounted.
- `judge(judged: JudgmentInput, *, client: Any, config: Any, repository: Any, owner_id: str, route: str, already_paid: int=0) -> Judgment` ([source](../../../../../../src/learnloop/attempts/reveal_judgment.py), line 206) — Ask the Decider (``client``) once, and once more if the response breaks the contract, within :data:`CALL_BUDGET` less the ``already_paid`` calls an earlier execution made for this display (that run's position: a resumed judgment sends the re-ask when one call was made).

### Module constants

- `QUESTION_SET_VERSION` ([src/learnloop/attempts/reveal_judgment.py](../../../../../../src/learnloop/attempts/reveal_judgment.py), line 40)
- `TASK` ([src/learnloop/attempts/reveal_judgment.py](../../../../../../src/learnloop/attempts/reveal_judgment.py), line 42)
- `MAX_CRITERIA` ([src/learnloop/attempts/reveal_judgment.py](../../../../../../src/learnloop/attempts/reveal_judgment.py), line 44)
- `MAX_PASSAGES` ([src/learnloop/attempts/reveal_judgment.py](../../../../../../src/learnloop/attempts/reveal_judgment.py), line 46)
- `PROMPT` ([src/learnloop/attempts/reveal_judgment.py](../../../../../../src/learnloop/attempts/reveal_judgment.py), line 48)
- `CORRECTION` ([src/learnloop/attempts/reveal_judgment.py](../../../../../../src/learnloop/attempts/reveal_judgment.py), line 59)
- `CALL_BUDGET` ([src/learnloop/attempts/reveal_judgment.py](../../../../../../src/learnloop/attempts/reveal_judgment.py), line 67)
- `BUDGET_SPENT` ([src/learnloop/attempts/reveal_judgment.py](../../../../../../src/learnloop/attempts/reveal_judgment.py), line 68)
- `GAVE_AWAY` ([src/learnloop/attempts/reveal_judgment.py](../../../../../../src/learnloop/attempts/reveal_judgment.py), line 69)

### Explicit exports

`__all__` declares:

- `BUDGET_SPENT`
- `CALL_BUDGET`
- `CORRECTION`
- `FAILED`
- `GAVE_AWAY`
- `INVALID`
- `InvalidJudgment`
- `Judgment`
- `JudgmentInput`
- `MAX_CRITERIA`
- `MAX_PASSAGES`
- `NO_RUBRIC`
- `OK`
- `PROMPT`
- `QUESTION_SET_VERSION`
- `REFUSED`
- `StartReceiptUnstored`
- `TASK`
- `TOO_MANY_CRITERIA`
- `UNAVAILABLE`
- `decode`
- `input_hash`
- `judge`
- `passages`
- `request`

## Internal implementation anchors

- `_receipts(repository: Any, owner_id: str) -> Any` ([source](../../../../../../src/learnloop/attempts/reveal_judgment.py), line 190) — The judgment's receipt sink: a call's start receipt is stored before its request is sent, or the request is refused; every other receipt (a finish, a transport's per-request one) stays best-effort, as for every caller.

## Who imports or calls it

> [!note] Static evidence boundary
> “Calls” below means a direct call through a statically imported name that the AST can resolve. Registry, entry-point, reflection, and string-based dispatch can add runtime consumers.

- [[Reference/Modules/learnloop/attempts/reveal_verdict_job|learnloop.attempts.reveal_verdict_job]] — imports `module`; statically calls `Judgment`, `JudgmentInput`, `input_hash`, `judge`

## Dependencies

### LearnLoop dependencies

- [[Reference/Modules/learnloop/ai/decisions|learnloop.ai.decisions]] — imports `ChoiceAnswer`, `ChoiceQuestion`, `MAX_CHOICE_OPTIONS`, `MAX_QUESTIONS`, `choice_probabilities`, `validate_questions`; calls `ChoiceQuestion`, `choice_probabilities`, `validate_questions`
- [[Reference/Modules/learnloop/ai/errors|learnloop.ai.errors]] — imports `AIInterrupted`, `AIProviderUnavailable`
- [[Reference/Modules/learnloop/ai/execution|learnloop.ai.execution]] — imports `content_key`; calls `content_key`
- [[Reference/Modules/learnloop/ai/review_spend|learnloop.ai.review_spend]] — imports `ReviewSpend`; calls `ReviewSpend`
- [[Reference/Modules/learnloop/ai/spend|learnloop.ai.spend]] — imports `SpendCaps`, `SpendLimitExceeded`; calls `SpendCaps`
- [[Reference/Modules/learnloop/decider_judgments|learnloop.decider_judgments]] — imports `argmax`, `ask_decider`; calls `argmax`, `ask_decider`

### Platform and third-party dependencies

- Standard library: `__future__`, `collections`, `dataclasses`, `json`, `re`, `time`, `typing`
- Third party: none imported directly

## Larger workflow participation

Use this module in context through:

- [[Process Model Output]]
- [[Inspect Persistent State]]

Static participation evidence comes from [[Reference/Modules/learnloop/attempts/reveal_verdict_job|learnloop.attempts.reveal_verdict_job]].

The workflow notes own end-to-end sequencing; this reference owns only the module-level source map, contracts, and change surface.

## Tests that define behavior

- [tests/identity_pins_helpers.py](../../../../../../tests/identity_pins_helpers.py) — direct import
- [tests/reveal_feedback_helpers.py](../../../../../../tests/reveal_feedback_helpers.py) — direct import
- [tests/test_reveal_feedback.py](../../../../../../tests/test_reveal_feedback.py) — direct import
  - `test_a_pending_reply_that_is_judged_later_is_listed_once_marked`
  - `test_a_reply_stating_a_long_key_exactly_says_so`
  - `test_each_no_answer_status_is_listed_with_no_criteria`
  - `test_judged_and_pending_replies_are_listed_oldest_first`
- [tests/test_reveal_verdict_knowledge.py](../../../../../../tests/test_reveal_verdict_knowledge.py) — direct import
  - `test_a_display_whose_calls_were_all_made_is_never_asked_again`
- [tests/test_reveal_verdicts.py](../../../../../../tests/test_reveal_verdicts.py) — direct import
  - `test_a_broken_response_is_asked_once_more_then_given_up`
  - `test_a_judgment_without_a_rubric_or_with_too_many_criteria_is_not_asked`
  - `test_a_quote_not_in_the_shown_text_is_refused`
  - `test_a_response_mended_by_the_re_ask_is_a_verdict`
  - `test_each_no_answer_status_leaves_the_count_deciding`
  - `test_no_routed_decider_is_no_answer`

## Modification guidance

- Change reveal judgment policy here when attempts owns the invariant; expose cross-domain use through public names and avoid new private or function-local dependency edges.
- Run the directly importing tests below, then the architecture/import-linter checks when imports or public ownership change.
- Treat `__all__` as an intentional compatibility surface and update consumers and documentation when it changes.

### Regeneration and review checklist

1. Modify [src/learnloop/attempts/reveal_judgment.py](../../../../../../src/learnloop/attempts/reveal_judgment.py) and its owning tests.
2. Regenerate [[Module Catalog]] so imports, symbols, source provenance, and test anchors remain current.
3. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_validate.py`.
4. If ownership or workflow behavior changed, update the linked canonical concept or workflow note—not a duplicate explanation here.
