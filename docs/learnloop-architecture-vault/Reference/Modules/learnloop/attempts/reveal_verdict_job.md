---
title: "learnloop.attempts.reveal_verdict_job"
type: "module-reference"
status: "current"
refactor_status: "ACTIVE"
version: "1.0.0"
source_path: "src/learnloop/attempts/reveal_verdict_job.py"
source_paths:
  - "src/learnloop/attempts/reveal_verdict_job.py"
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
  - "learnloop.attempts.reveal_verdict_job module"
  - "src/learnloop/attempts/reveal_verdict_job.py"
tags:
  - "docs/module"
  - "architecture/reference"
  - "refactor/active"
  - "layer/domain"
  - "package/learnloop-attempts"
---

# `learnloop.attempts.reveal_verdict_job`

> [!info] Generated source reference
> Facts in this note are generated from the Python AST and repository tests, at the commit in [[Reference/_generated|Generated Reference Provenance]]. Purpose and change guidance are conservative inferences from those facts. Regenerate with `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_generate.py`; do not hand-edit generated sections.

Up: [[Reference/Modules/learnloop/attempts/_package|learnloop.attempts]] · Root: [[Module Catalog]] · Jump to [[#Public API|API]], [[#Who imports or calls it|callers]], [[#Tests that define behavior|tests]], or [[#Modification guidance|change guidance]].

## Why this module exists

`learnloop.attempts.reveal_verdict_job` exists within [[Reference/Modules/learnloop/attempts/_package|learnloop.attempts]] to own the behavior summarized by its module contract: The reveal verdict of a shown tutor reply bound to a practice item: the job, and its sweep.

The authoritative system-level explanation remains in [[Learning System]]; this note records where this source module participates rather than restating those concepts.

^module-purpose

## Source facts

| Fact | Value |
|---|---|
| Source | [src/learnloop/attempts/reveal_verdict_job.py](../../../../../../src/learnloop/attempts/reveal_verdict_job.py) |
| Source lines | 473 |
| Owning package | [[Reference/Modules/learnloop/attempts/_package|learnloop.attempts]] |
| Architecture layer | `domain` |
| Refactor status | `ACTIVE` |

## Public API

- `class SpendDeferred(Exception)` ([source](../../../../../../src/learnloop/attempts/reveal_verdict_job.py), line 57) — The shared daily envelope refused the request: nothing was sent or stored; the display waits.
- `judged_here(vault: Any) -> bool` ([source](../../../../../../src/learnloop/attempts/reveal_verdict_job.py), line 61)
- `judge_display(vault: Any, repository: Any, event_id: str, *, envelope: Any, client_factory: Callable[[], Any] | None=None, owner: str, clock: Clock | None=None) -> dict[str, Any] | None` ([source](../../../../../../src/learnloop/attempts/reveal_verdict_job.py), line 140) — Judge one shown tutor reply once from its recorded input, and store its verdict; the stored row (an earlier one when it was judged already), or None when nothing was stored: not a judged display, below the tag, a live claim of another execution, or a cancellation (which leaves i…
- `open_displays(vault: Any, repository: Any) -> list[str]` ([source](../../../../../../src/learnloop/attempts/reveal_verdict_job.py), line 272) — The sweep's displays: answered tutor replies on a practice item with no verdict, whose window is still open (no attempt on the item at or after the display's instant), oldest first.
- `sweep(vault: Any, repository: Any, *, envelope: Any, client_factory: Callable[[], Any] | None=None, owner: str, clock: Clock | None=None, cancelled: Callable[[], bool] | None=None) -> int` ([source](../../../../../../src/learnloop/attempts/reveal_verdict_job.py), line 295) — Judge every open display (:func:`open_displays`) in turn; how many verdicts were stored.
- `pending_read_statements(practice_item_id: str, *, until: str) -> list[tuple[str, list[Any]]]` ([source](../../../../../../src/learnloop/attempts/reveal_verdict_job.py), line 330) — Every statement the pending read runs, with representative parameters (for a query-plan check).
- `help_reveals(repository: Any, attempt: dict[str, Any], graded_criteria: list[dict[str, Any]] | None=None) -> list[dict[str, Any]]` ([source](../../../../../../src/learnloop/attempts/reveal_verdict_job.py), line 431) — What each tutor reply shown in an attempt's window (after the item's previous attempt, up to the attempt) was judged to show, for its feedback, oldest first: each display's status, whether it gave the answer away, and per criterion its judgment with the quote that proves it.
- `feedback_fields(repository: Any, attempt: dict[str, Any], *, debug_payload: Mapping[str, Any], graded_criteria: list[dict[str, Any]] | None) -> dict[str, Any]` ([source](../../../../../../src/learnloop/attempts/reveal_verdict_job.py), line 446) — What feedback carries at the tag about tutor help: ``help_reveals``, and ``reveal_primed_by`` (what made the answer practice with help: the verdict, the count, or nothing) only when the window held a judgment input, so an attempt with none serializes as it would without verdicts.

### Module constants

- `LOG` ([src/learnloop/attempts/reveal_verdict_job.py](../../../../../../src/learnloop/attempts/reveal_verdict_job.py), line 44)
- `DISPLAY_KIND` ([src/learnloop/attempts/reveal_verdict_job.py](../../../../../../src/learnloop/attempts/reveal_verdict_job.py), line 46)
- `CLAIM_TASK` ([src/learnloop/attempts/reveal_verdict_job.py](../../../../../../src/learnloop/attempts/reveal_verdict_job.py), line 48)
- `LEASE_SECONDS` ([src/learnloop/attempts/reveal_verdict_job.py](../../../../../../src/learnloop/attempts/reveal_verdict_job.py), line 50)
- `NO_INPUT` ([src/learnloop/attempts/reveal_verdict_job.py](../../../../../../src/learnloop/attempts/reveal_verdict_job.py), line 52)
- `PENDING` ([src/learnloop/attempts/reveal_verdict_job.py](../../../../../../src/learnloop/attempts/reveal_verdict_job.py), line 54)
- `_CANDIDATES_SQL` ([src/learnloop/attempts/reveal_verdict_job.py](../../../../../../src/learnloop/attempts/reveal_verdict_job.py), line 321)
- `_INPUT_SQL` ([src/learnloop/attempts/reveal_verdict_job.py](../../../../../../src/learnloop/attempts/reveal_verdict_job.py), line 323)
- `_VERDICT_SQL` ([src/learnloop/attempts/reveal_verdict_job.py](../../../../../../src/learnloop/attempts/reveal_verdict_job.py), line 325)
- `_SHOWN_AT_SQL` ([src/learnloop/attempts/reveal_verdict_job.py](../../../../../../src/learnloop/attempts/reveal_verdict_job.py), line 326)

### Explicit exports

`__all__` declares:

- `CLAIM_TASK`
- `DISPLAY_KIND`
- `LEASE_SECONDS`
- `NO_INPUT`
- `PENDING`
- `SpendDeferred`
- `feedback_fields`
- `help_reveals`
- `judge_display`
- `judged_here`
- `open_displays`
- `pending_read_statements`
- `sweep`

## Internal implementation anchors

- `_displayed_at(repository: Any, event: dict[str, Any]) -> str` ([source](../../../../../../src/learnloop/attempts/reveal_verdict_job.py), line 65) — When the reply was shown, as the ledger placed it: its ``tutor_answer`` row's instant when it wrote one, else when the answer completed.
- `_judgment_input(payload: dict[str, Any]) -> RJ.JudgmentInput` ([source](../../../../../../src/learnloop/attempts/reveal_verdict_job.py), line 76)
- `_ledger_rows(repository: Any, event_id: str, judged: RJ.JudgmentInput, outcome: RJ.Judgment, clock: Clock | None) -> list[str]` ([source](../../../../../../src/learnloop/attempts/reveal_verdict_job.py), line 83) — One ``judgment_ledger`` row per question answered (every distribution kept), or one naming the status when the Decider was asked and gave no answer.
- `_paid(repository: Any, event_id: str) -> int` ([source](../../../../../../src/learnloop/attempts/reveal_verdict_job.py), line 108) — The calls already made for a display under this question set (its input is recorded once, so they were made on this same input), counted from their receipts.
- `_ask(vault: Any, repository: Any, judged: RJ.JudgmentInput, event_id: str, client_factory: Any, envelope: Any, paid: int=0) -> RJ.Judgment` ([source](../../../../../../src/learnloop/attempts/reveal_verdict_job.py), line 116) — The judgment under the shared daily envelope; :class:`SpendDeferred` when it refuses.
- `_store_unasked(vault: Any, repository: Any, event: dict[str, Any], *, status: str, judged: RJ.JudgmentInput | None=None, digest: str | None=None, contract_version_id: str | None=None, claim_key: str | None=None, holder: str | None=None, clock: Clock | None) -> dict[str, Any] | None` ([source](../../../../../../src/learnloop/attempts/reveal_verdict_job.py), line 222) — A verdict that asks nothing and claims nothing: ``no_input`` (no input was recorded) or ``budget_spent`` (the display's calls were already made, by an execution that stored nothing).
- `_unjudged_between(connection: Any, *, practice_item_id: str, since: str | None, until: str) -> list[dict[str, Any]]` ([source](../../../../../../src/learnloop/attempts/reveal_verdict_job.py), line 341) — The displays of the item shown in ``(since, until]`` whose judgment input was recorded and that have no verdict yet, with the instant each was shown (as :func:`open_displays` places it) and its recorded input, oldest first.
- `_shown_length(recorded: dict[str, Any] | None) -> int | None` ([source](../../../../../../src/learnloop/attempts/reveal_verdict_job.py), line 362) — The length of what the display showed, as its judgment read it (a quote from 0 to it is the whole reply).
- `_matches_graded(criterion_id: str, recorded: dict[str, Any] | None, graded: dict[str, str]) -> bool` ([source](../../../../../../src/learnloop/attempts/reveal_verdict_job.py), line 368) — Whether a judged criterion is the one the grade stands on: the same id with the same wording in the judgment's recorded input and in the graded contract.
- `_window(repository: Any, attempt: dict[str, Any]) -> tuple[str, str, str | None]` ([source](../../../../../../src/learnloop/attempts/reveal_verdict_job.py), line 376)
- `_entries(repository: Any, attempt: dict[str, Any], graded_criteria: list[dict[str, Any]] | None) -> tuple[list[dict[str, Any]], bool]` ([source](../../../../../../src/learnloop/attempts/reveal_verdict_job.py), line 383) — The feedback entries of :func:`help_reveals`, and whether any display in the window had a judgment input.

## Who imports or calls it

> [!note] Static evidence boundary
> “Calls” below means a direct call through a statically imported name that the AST can resolve. Registry, entry-point, reflection, and string-based dispatch can add runtime consumers.

- [[Reference/Modules/learnloop_sidecar/handlers/serializers|learnloop_sidecar.handlers.serializers]] — imports `module`; statically calls `feedback_fields`, `judged_here`
- [[Reference/Modules/learnloop_sidecar/reveal_judgments|learnloop_sidecar.reveal_judgments]] — imports `SpendDeferred`, `judge_display`, `judged_here`, `open_displays`, `sweep`; statically calls `judge_display`, `judged_here`, `open_displays`, `sweep`

## Dependencies

### LearnLoop dependencies

- [[Reference/Modules/learnloop/ai/errors|learnloop.ai.errors]] — imports `AIInterrupted`
- [[Reference/Modules/learnloop/ai/execution|learnloop.ai.execution]] — imports `content_key`; calls `content_key`
- [[Reference/Modules/learnloop/ai/spend|learnloop.ai.spend]] — imports `spend_envelopes`; calls `spend_envelopes`
- [[Reference/Modules/learnloop/algorithm_versions|learnloop.algorithm_versions]] — imports `reveal_verdicts_judged`; calls `reveal_verdicts_judged`
- [[Reference/Modules/learnloop/attempts/reveal_decisions|learnloop.attempts.reveal_decisions]] — imports `recorded_primed_by`; calls `recorded_primed_by`
- [[Reference/Modules/learnloop/attempts/reveal_judgment|learnloop.attempts.reveal_judgment]] — imports `module`; calls `Judgment`, `JudgmentInput`, `input_hash`, `judge`
- [[Reference/Modules/learnloop/clock|learnloop.clock]] — imports `Clock`, `utc_now_iso`; calls `utc_now_iso`
- [[Reference/Modules/learnloop/db/connection|learnloop.db.connection]] — imports `connect`; calls `connect`
- [[Reference/Modules/learnloop/db/stores/judgment_claims|learnloop.db.stores.judgment_claims]] — imports `CLAIMED`, `claim_work`, `complete_claim`, `holds_claim`, `lease_holder`, `live_lease`, `release_claim`; calls `claim_work`, `complete_claim`, `holds_claim`, `lease_holder`, `live_lease`, `release_claim`
- [[Reference/Modules/learnloop/db/stores/judgments|learnloop.db.stores.judgments]] — imports `append_judgment`; calls `append_judgment`
- [[Reference/Modules/learnloop/db/stores/model_calls|learnloop.db.stores.model_calls]] — imports `root_calls`; calls `root_calls`
- [[Reference/Modules/learnloop/db/stores/reveal_verdicts|learnloop.db.stores.reveal_verdicts]] — imports `module`; calls `decoded_criteria`, `input_for`, `insert_verdict`, `verdict_for_display`, `verdicts_between`, `watermark_of`
- [[Reference/Modules/learnloop/decider_judgments|learnloop.decider_judgments]] — imports `ROUTE`, `client_for`; calls `client_for`
- [[Reference/Modules/learnloop/ids|learnloop.ids]] — imports `new_ulid`; calls `new_ulid`

### Platform and third-party dependencies

- Standard library: `__future__`, `collections`, `contextlib`, `json`, `logging`, `sqlite3`, `typing`
- Third party: none imported directly

## Larger workflow participation

Use this module in context through:

- [[Process Model Output]]
- [[Inspect Persistent State]]

Static participation evidence comes from [[Reference/Modules/learnloop_sidecar/handlers/serializers|learnloop_sidecar.handlers.serializers]], [[Reference/Modules/learnloop_sidecar/reveal_judgments|learnloop_sidecar.reveal_judgments]].

The workflow notes own end-to-end sequencing; this reference owns only the module-level source map, contracts, and change surface.

## Tests that define behavior

- [tests/reveal_verdict_fakes.py](../../../../../../tests/reveal_verdict_fakes.py) — direct import
- [tests/test_reveal_feedback.py](../../../../../../tests/test_reveal_feedback.py) — direct import
  - `test_a_reply_not_yet_judged_is_listed_pending`
  - `test_each_no_answer_status_is_listed_with_no_criteria`
  - `test_judged_and_pending_replies_are_listed_oldest_first`
- [tests/test_reveal_feedback_review.py](../../../../../../tests/test_reveal_feedback_review.py) — direct import
  - `test_a_lexical_only_priming_with_no_judgment_input_serializes_as_stage_1a`
  - `test_an_attempt_with_no_help_in_its_window_serializes_as_stage_1a`
  - `test_below_the_tag_the_help_fields_are_never_computed`
  - `test_the_pending_read_uses_indexes_and_full_identities`
- [tests/test_reveal_verdict_knowledge.py](../../../../../../tests/test_reveal_verdict_knowledge.py) — direct import
  - `test_a_deferral_after_a_paid_call_resumes_with_what_is_left_of_the_budget`
  - `test_a_display_whose_calls_were_all_made_is_never_asked_again`
  - `test_a_display_without_a_recorded_input_is_never_judged_on_less`
  - `test_a_start_receipt_that_cannot_be_stored_sends_nothing_and_defers_the_display`
  - `test_a_sweep_never_spends_the_budget_of_a_display_whose_last_request_is_in_flight`
  - `test_an_overlapping_sweep_never_pays_twice_for_one_display`
  - `test_the_job_and_the_sweep_judge_the_same_recorded_input`
  - `test_the_sweep_counts_a_window_closed_by_an_attempt_in_the_displays_second`
  - `test_the_sweep_stops_when_the_daily_envelope_refuses`
- [tests/test_reveal_verdicts.py](../../../../../../tests/test_reveal_verdicts.py) — direct import
  - `test_a_cancellation_stores_nothing_and_the_sweep_takes_the_display_up`
  - `test_a_shown_reply_is_judged_off_the_reply_and_an_open_one_at_the_next_open`
  - `test_a_spend_refusal_defers_the_display_and_stores_nothing`
  - `test_below_the_tag_nothing_is_judged`
  - `test_no_routed_decider_is_no_answer`
  - `test_the_sweep_judges_only_displays_whose_window_is_open`

## Modification guidance

- Change reveal verdict job policy here when attempts owns the invariant; expose cross-domain use through public names and avoid new private or function-local dependency edges.
- Run the directly importing tests below, then the architecture/import-linter checks when imports or public ownership change.
- Treat `__all__` as an intentional compatibility surface and update consumers and documentation when it changes.

### Regeneration and review checklist

1. Modify [src/learnloop/attempts/reveal_verdict_job.py](../../../../../../src/learnloop/attempts/reveal_verdict_job.py) and its owning tests.
2. Regenerate [[Module Catalog]] so imports, symbols, source provenance, and test anchors remain current.
3. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_validate.py`.
4. If ownership or workflow behavior changed, update the linked canonical concept or workflow note—not a duplicate explanation here.
