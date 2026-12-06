---
title: "learnloop.serve_eligibility"
type: "module-reference"
status: "current"
refactor_status: "ACTIVE"
version: "1.0.0"
source_path: "src/learnloop/serve_eligibility.py"
source_paths:
  - "src/learnloop/serve_eligibility.py"
generated: true
generated_at: "2026-11-02"
package: "learnloop"
layer: "domain"
concepts:
  - "Architecture Overview"
workflows:
  - "Initialize a Vault"
  - "Start a Learning Cycle"
aliases:
  - "learnloop.serve_eligibility module"
  - "src/learnloop/serve_eligibility.py"
tags:
  - "docs/module"
  - "architecture/reference"
  - "refactor/active"
  - "layer/domain"
  - "package/learnloop"
---

# `learnloop.serve_eligibility`

> [!info] Generated source reference
> Facts in this note are generated from the Python AST and repository tests, at the commit in [[Reference/_generated|Generated Reference Provenance]]. Purpose and change guidance are conservative inferences from those facts. Regenerate with `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_generate.py`; do not hand-edit generated sections.

Up: [[Reference/Modules/learnloop/_package|learnloop]] · Root: [[Module Catalog]] · Jump to [[#Public API|API]], [[#Who imports or calls it|callers]], [[#Tests that define behavior|tests]], or [[#Modification guidance|change guidance]].

## Why this module exists

`learnloop.serve_eligibility` exists within [[Reference/Modules/learnloop/_package|learnloop]] to own the behavior summarized by its module contract: One serve/administration eligibility decision (the "one eligibility decision" stage, ``docs/reviews/serve-eligibility-decision.md``).

The authoritative system-level explanation remains in [[Architecture Overview]]; this note records where this source module participates rather than restating those concepts.

^module-purpose

## Source facts

| Fact | Value |
|---|---|
| Source | [src/learnloop/serve_eligibility.py](../../../../../src/learnloop/serve_eligibility.py) |
| Source lines | 1349 |
| Owning package | [[Reference/Modules/learnloop/_package|learnloop]] |
| Architecture layer | `domain` |
| Refactor status | `ACTIVE` |

## Public API

- `trace_hash(learner_answer_md: str | None) -> str` ([source](../../../../../src/learnloop/serve_eligibility.py), line 188) — The identity of a learner's whole trace (the answer and the volunteered line, as ``trace_evidence.compose_learner_trace`` composes them).
- `disclosure_identity(row: Mapping[str, Any]) -> dict[str, Any] | None` ([source](../../../../../src/learnloop/serve_eligibility.py), line 195) — The structured identity a disclosure row carries, or None for any row that is not a well-formed current-version disclosure (legacy rows too).
- `is_own_disclosure(row: Mapping[str, Any], submission_id: str | None, learner_answer_md: str | None) -> bool` ([source](../../../../../src/learnloop/serve_eligibility.py), line 232) — Is ``row`` the disclosure of exactly this submission: the same retry key AND the hash of exactly this trace, each compared for equality (round 5, F1-2)?
- `attributable_disclosure_ids(rows: Iterable[Mapping[str, Any]], *, practice_item_id: str, submission_id: str | None, learner_answer_md: str | None) -> frozenset[str]` ([source](../../../../../src/learnloop/serve_eligibility.py), line 250) — THE disclosures attributable to one submission: the plain self-grade disclosure rows (``answer_display``) on the item itself whose identity is exactly this submission's retry key and trace (:func:`is_own_disclosure`).
- `is_attributable(row: Mapping[str, Any], *, practice_item_id: str, submission_id: str | None, learner_answer_md: str | None) -> bool` ([source](../../../../../src/learnloop/serve_eligibility.py), line 282) — One row of :func:`attributable_disclosure_ids`: a plain self-grade disclosure (``answer_display``) on the item itself, carrying exactly this submission's retry key and trace.
- `class ServingDraft` ([source](../../../../../src/learnloop/serve_eligibility.py), line 296) — The draft a serve in one session would submit, when a plain self-grade froze it and the session's current draft is still exactly that (``reveal_ledger.serving_draft`` reads it, once per batch): its item, retry key and whole trace.
- `draft_on(draft: ServingDraft | None, practice_item_id: str) -> tuple[str | None, str | None]` ([source](../../../../../src/learnloop/serve_eligibility.py), line 306) — ``(retry key, trace)`` of ``draft`` when it is on ``practice_item_id``, else ``(None, None)`` (no exemption).
- `attempt_submission(repository: Any, attempt_id: str | None, practice_item_id: str | None) -> tuple[str | None, str | None]` ([source](../../../../../src/learnloop/serve_eligibility.py), line 314) — ``(retry key, trace)`` of the committed attempt ``attempt_id`` on this item: the identity its own disclosure rows must match exactly; ``(None, None)`` without an id, or for an attempt on another item (no exemption).
- `class RevealRow` ([source](../../../../../src/learnloop/serve_eligibility.py), line 331) — One ``reveal_events`` row (every column the decision reads).
  - `routine(self) -> bool` (line 344; public)
  - `from_row(cls, row: Mapping[str, Any]) -> RevealRow` (line 348; public)
- `class AnswerShown` ([source](../../../../../src/learnloop/serve_eligibility.py), line 371) — What the reveal ledger says was shown of an answer, in one reader's scope and window.
  - `any_shown(self) -> bool` (line 389; public)
  - `reaches(self, cutoff: float) -> bool` (line 392; public)
- `answer_shown(reveals: Iterable[Any], *, practice_item_id: str | None=None, learning_object_id: str | None=None, since: str | None=None, until: str | None=None, rule: Callable[[Any], bool] | None=None) -> AnswerShown` ([source](../../../../../src/learnloop/serve_eligibility.py), line 396) — THE read of "was this answer shown", from ledger rows (:class:`RevealRow` or mappings).
- `read_answer_shown(repository: Any, *, practice_item_id: str | None, learning_object_id: str | None=None, since: str | None=None, until: str | None=None, rule: Callable[[Any], bool] | None=None) -> AnswerShown` ([source](../../../../../src/learnloop/serve_eligibility.py), line 429) — :func:`answer_shown` over the rows the ledger holds on the item or its learning object in ``(since, until]`` (``Repository.reveal_events_for_target``, oldest first; with neither target, nothing), for a reader that holds a repository rather than rows.
- `answer_shown_where(*, items: Sequence[str] | None=None, basis: str | None=None, since: str | None=None, since_inclusive: bool=False, until: str | None=None, linked_attempt_id: str | None=None, linked_kinds: Sequence[str]=(), routine_from: str | None=None, routine_by_coverage_only: bool=False, bound: str | None=None, unlinked_kinds: Sequence[str]=(), exclude_ids: Sequence[str]=()) -> tuple[str, list[Any]]` ([source](../../../../../src/learnloop/serve_eligibility.py), line 453) — The ``WHERE`` clause (empty: every row) and its parameters of one reader's window over ``reveal_events``: * ``items``: rows on these items only; ``basis``: rows with exactly this basis; * ``since`` (exclusive, or inclusive with ``since_inclusive``) and ``until`` (inclusive): the…
- `items_shown(connection: Any, *, cutoff: float | None=None, **window: Any) -> set[str]` ([source](../../../../../src/learnloop/serve_eligibility.py), line 535) — The items whose answer was shown in the window (:func:`answer_shown_where`): any row (``cutoff`` None), or rows summing to ``cutoff`` or more (SQLite's compensated ``SUM``, as :class:`AnswerShown` sums).
- `shown_exists(connection: Any, **window: Any) -> bool` ([source](../../../../../src/learnloop/serve_eligibility.py), line 549) — Whether any row counts in the window (:func:`answer_shown_where`): the first match answers, so the work does not grow with an item's history.
- `rows_shown(connection: Any, columns: Sequence[str], *, distinct: bool=False, order: str | None=None, **window: Any) -> list[Any]` ([source](../../../../../src/learnloop/serve_eligibility.py), line 558) — The rows that count in the window (:func:`answer_shown_where`), as ``columns``: in ``order`` when it names columns, else in the order SQLite reads them (a reader that records the row ids keeps the order it always had).
- `total_shown(connection: Any, **window: Any) -> float` ([source](../../../../../src/learnloop/serve_eligibility.py), line 569) — The rows' summed amount in the window (:func:`answer_shown_where`); 0.0 for none.
- `shown_before_sql(*, alias: str, item: str, before: str) -> str` ([source](../../../../../src/learnloop/serve_eligibility.py), line 578) — ``EXISTS`` a row on the outer query's item stamped strictly before its instant (``item`` and ``before`` are the outer query's column expressions), for a reader that filters its own rows in SQL.
- `class FollowupTask` ([source](../../../../../src/learnloop/serve_eligibility.py), line 587) — One open (``pending`` or ``served``) follow-up task selecting the item.
  - `cold(self) -> bool` (line 598; public)
  - `unexpired(self, at: str) -> bool` (line 601; public)
  - `due(self, at: str) -> bool` (line 604; public)
  - `from_row(cls, row: Mapping[str, Any]) -> FollowupTask` (line 609; public)
- `class EligibilityInputs` ([source](../../../../../src/learnloop/serve_eligibility.py), line 621) — Everything the decision reads, as of one instant.
- `class EligibilityDecision` ([source](../../../../../src/learnloop/serve_eligibility.py), line 674) — What a path may do with the item now, and why (inspectable: callers log :meth:`record` where they already record serving decisions).
  - `serves(self) -> bool` (line 703; public) — Can the path serve the item as it asked?
  - `writes(self) -> bool` (line 709; public) — Does acting on the decision write anything (a re-time, a withdrawal)?
  - `record(self) -> dict[str, Any]` (line 714; public)
- `class SubmitExposure` ([source](../../../../../src/learnloop/serve_eligibility.py), line 753) — Submit's reading of the item's exposure at one instant.
- `submit_exposure(inputs: EligibilityInputs) -> SubmitExposure` ([source](../../../../../src/learnloop/serve_eligibility.py), line 767) — Submit's auto-prime total, exactly as its SQL twin :func:`total_shown` computes it (and ``attempts.reveal_total_for_submission`` subtracts the draft's own disclosure), row for row: * the item's rows only; * a routine display counts by its coverage: stamped at or after ``routine_…
- `active_task(inputs: EligibilityInputs) -> FollowupTask | None` ([source](../../../../../src/learnloop/serve_eligibility.py), line 835) — The task submit answers: the first due, unexpired open task of ANY kind selecting the item (``Repository.active_followup_task_for_item``, its order).
- `cold_task_holds(inputs: EligibilityInputs, task: FollowupTask) -> list[tuple[RevealRow, str, str]]` ([source](../../../../../src/learnloop/serve_eligibility.py), line 846) — The serving holds on one cold task now, each ``(row, released_at, reason)``: the scheduler's deferral scope, the item or anywhere in its learning object.
- `reveals_holding(rows: Iterable[Mapping[str, Any]], *, practice_item_id: str, since: str, now: str, draft: ServingDraft | None=None) -> list[tuple[Mapping[str, Any], str]]` ([source](../../../../../src/learnloop/serve_eligibility.py), line 876) — The ledger rows (the item's and its learning object's, as read) that hold a cold task created at ``since`` back now, each with the first moment it no longer holds it, oldest first: the queue's held-back list.
- `decide(inputs: EligibilityInputs, request: str) -> EligibilityDecision` ([source](../../../../../src/learnloop/serve_eligibility.py), line 921) — THE decision.
- `gather(repository: Any, *, practice_item_id: str, learning_object_id: str | None, at: str, window_until: str | None=None, submission_id: str | None=None, learner_answer_md: str | None=None, declared_primed: bool=False, auto_primed: bool=False, hints_used: int=0, attempt_type: str | None=None, reveal_rows: Sequence[Mapping[str, Any]] | None=None, check_created_at: str | None=None, draft: ServingDraft | None=None) -> EligibilityInputs` ([source](../../../../../src/learnloop/serve_eligibility.py), line 1112) — Read the decision's inputs for one item from ``repository``.
- `cold_check_due_now(repository: Any, *, practice_item_id: str, learning_object_id: str | None, at: str, submission_id: str | None=None, learner_answer_md: str | None=None, draft: ServingDraft | None=None) -> bool` ([source](../../../../../src/learnloop/serve_eligibility.py), line 1171) — Is the item a cold follow-up check taken now: a cold task selecting it is due at ``at`` (``not_before`` passed, window open) and :func:`decide` administers it cold (an item whose answer was shown or that was practised since is practice).
- `check_once_at_attempt(repository: Any, *, practice_item_id: str, learning_object_id: str | None, attempt_id: str, attempt_at: str, check_created_at: str | None) -> EligibilityDecision` ([source](../../../../../src/learnloop/serve_eligibility.py), line 1195) — The ``CHECK_ONCE`` decision as it stood when an attempt was submitted (daily-loop DL2 Codex re-review F3): only an attempt the decision would have served cold can answer a "Check once".
- `pending_writes(decision: EligibilityDecision) -> dict[str, str | None]` ([source](../../../../../src/learnloop/serve_eligibility.py), line 1251) — The decision's writes as one map, for a reader that must judge as if they were made without making them (the CLI's validation before it prompts, a dry run): task id -> its new ``not_before``, or None for a withdrawn task.
- `with_pending_writes(inputs: EligibilityInputs, writes: Mapping[str, str | None] | None) -> EligibilityInputs` ([source](../../../../../src/learnloop/serve_eligibility.py), line 1262) — ``inputs`` as they would read once ``writes`` (:func:`pending_writes`) were made: re-timed tasks pushed (monotone), withdrawn ones gone.
- `retime(repository: Any, decision: EligibilityDecision, *, clock: Any=None) -> None` ([source](../../../../../src/learnloop/serve_eligibility.py), line 1278) — Apply a decision's re-times (monotone pushes of ``not_before``; never the expiry, so an episode that keeps being revealed still censors at its original end).
- `log_decision(decision: EligibilityDecision, *, path: str) -> None` ([source](../../../../../src/learnloop/serve_eligibility.py), line 1287) — The decision's trace line, at the path that acted on it.

### Module constants

- `AUTO_PRIME_REVEAL_THRESHOLD` ([src/learnloop/serve_eligibility.py](../../../../../src/learnloop/serve_eligibility.py), line 82)
- `COLD_FOLLOWUP_TASK_KINDS` ([src/learnloop/serve_eligibility.py](../../../../../src/learnloop/serve_eligibility.py), line 86)
- `POST_ATTEMPT_REVEAL_KINDS` ([src/learnloop/serve_eligibility.py](../../../../../src/learnloop/serve_eligibility.py), line 90)
- `COLD_RETRIEVAL_DELAY` ([src/learnloop/serve_eligibility.py](../../../../../src/learnloop/serve_eligibility.py), line 94)
- `UNKNOWN_RELEASE` ([src/learnloop/serve_eligibility.py](../../../../../src/learnloop/serve_eligibility.py), line 98)
- `SUBMIT` ([src/learnloop/serve_eligibility.py](../../../../../src/learnloop/serve_eligibility.py), line 103)
- `COLD_CHECK` ([src/learnloop/serve_eligibility.py](../../../../../src/learnloop/serve_eligibility.py), line 105)
- `PROBE` ([src/learnloop/serve_eligibility.py](../../../../../src/learnloop/serve_eligibility.py), line 107)
- `QUICK_CHECK` ([src/learnloop/serve_eligibility.py](../../../../../src/learnloop/serve_eligibility.py), line 109)
- `CHECK_ONCE` ([src/learnloop/serve_eligibility.py](../../../../../src/learnloop/serve_eligibility.py), line 113)
- `REQUESTS` ([src/learnloop/serve_eligibility.py](../../../../../src/learnloop/serve_eligibility.py), line 115)
- `SERVE` ([src/learnloop/serve_eligibility.py](../../../../../src/learnloop/serve_eligibility.py), line 117)
- `SERVE_AS_ORDINARY` ([src/learnloop/serve_eligibility.py](../../../../../src/learnloop/serve_eligibility.py), line 118)
- `DEFER_UNTIL` ([src/learnloop/serve_eligibility.py](../../../../../src/learnloop/serve_eligibility.py), line 119)
- `REFUSE` ([src/learnloop/serve_eligibility.py](../../../../../src/learnloop/serve_eligibility.py), line 120)
- `ELIGIBLE` ([src/learnloop/serve_eligibility.py](../../../../../src/learnloop/serve_eligibility.py), line 125)
- `NO_COLD_CHECK` ([src/learnloop/serve_eligibility.py](../../../../../src/learnloop/serve_eligibility.py), line 127)
- `COLD_CHECK_ROUTINE_DISPLAY` ([src/learnloop/serve_eligibility.py](../../../../../src/learnloop/serve_eligibility.py), line 130)
- `COLD_CHECK_REVEALED_SINCE_SCHEDULED` ([src/learnloop/serve_eligibility.py](../../../../../src/learnloop/serve_eligibility.py), line 133)
- `COLD_CHECK_ANSWER_SHOWN` ([src/learnloop/serve_eligibility.py](../../../../../src/learnloop/serve_eligibility.py), line 138)
- `COLD_CHECK_PRACTISED_SINCE_SCHEDULED` ([src/learnloop/serve_eligibility.py](../../../../../src/learnloop/serve_eligibility.py), line 143)
- `COLD_CHECK_ASSISTED` ([src/learnloop/serve_eligibility.py](../../../../../src/learnloop/serve_eligibility.py), line 146)
- `COLD_CHECK_PRIMED` ([src/learnloop/serve_eligibility.py](../../../../../src/learnloop/serve_eligibility.py), line 148)
- `COLD_CHECK_AUTO_PRIMED` ([src/learnloop/serve_eligibility.py](../../../../../src/learnloop/serve_eligibility.py), line 152)
- `COLD_CHECK_HELP_TAKEN` ([src/learnloop/serve_eligibility.py](../../../../../src/learnloop/serve_eligibility.py), line 157)
- `PROBE_ITEM_ANSWER_SHOWN` ([src/learnloop/serve_eligibility.py](../../../../../src/learnloop/serve_eligibility.py), line 160)
- `QUICK_CHECK_ANSWER_SHOWN` ([src/learnloop/serve_eligibility.py](../../../../../src/learnloop/serve_eligibility.py), line 162)
- `CHECK_ONCE_ANSWER_SHOWN` ([src/learnloop/serve_eligibility.py](../../../../../src/learnloop/serve_eligibility.py), line 167)
- `COLD_CHECK_REFUSAL` ([src/learnloop/serve_eligibility.py](../../../../../src/learnloop/serve_eligibility.py), line 170)
- `SELF_GRADE_DISCLOSURE_BASIS` ([src/learnloop/serve_eligibility.py](../../../../../src/learnloop/serve_eligibility.py), line 177)
- `DISCLOSURE_IDENTITY_VERSION` ([src/learnloop/serve_eligibility.py](../../../../../src/learnloop/serve_eligibility.py), line 184)
- `DISCLOSURE_PREFIX` ([src/learnloop/serve_eligibility.py](../../../../../src/learnloop/serve_eligibility.py), line 185)

### Explicit exports

`__all__` declares:

- `AUTO_PRIME_REVEAL_THRESHOLD`
- `AnswerShown`
- `CHECK_ONCE`
- `CHECK_ONCE_ANSWER_SHOWN`
- `COLD_CHECK`
- `COLD_CHECK_ANSWER_SHOWN`
- `COLD_CHECK_AUTO_PRIMED`
- `COLD_CHECK_HELP_TAKEN`
- `COLD_CHECK_PRACTISED_SINCE_SCHEDULED`
- `COLD_FOLLOWUP_TASK_KINDS`
- `COLD_RETRIEVAL_DELAY`
- `DEFER_UNTIL`
- `EligibilityDecision`
- `EligibilityInputs`
- `FollowupTask`
- `PROBE`
- `QUICK_CHECK`
- `REFUSE`
- `RevealRow`
- `ROUTINE_DISPLAY_COVERAGE`
- `SERVE`
- `SERVE_AS_ORDINARY`
- `SUBMIT`
- `DISCLOSURE_IDENTITY_VERSION`
- `SELF_GRADE_DISCLOSURE_BASIS`
- `active_task`
- `answer_shown`
- `answer_shown_where`
- `attempt_submission`
- `ServingDraft`
- `attributable_disclosure_ids`
- `check_once_at_attempt`
- `cold_check_due_now`
- `cold_task_holds`
- `decide`
- `draft_on`
- `is_attributable`
- `reveals_holding`
- `disclosure_identity`
- `gather`
- `is_own_disclosure`
- `items_shown`
- `log_decision`
- `pending_writes`
- `read_answer_shown`
- `retime`
- `rows_shown`
- `shown_exists`
- `shown_before_sql`
- `submit_exposure`
- `total_shown`
- `trace_hash`
- `with_pending_writes`

## Internal implementation anchors

- `_unique_fields(pairs: list[tuple[str, Any]]) -> dict[str, Any]` ([source](../../../../../src/learnloop/serve_eligibility.py), line 220) — Reject a JSON object that names a field twice (``json.loads`` would keep the last value, round 6): such an identity is malformed.
- `_column(row: Any, name: str) -> Any` ([source](../../../../../src/learnloop/serve_eligibility.py), line 364) — A ledger row's column, from a :class:`RevealRow` or a row read as a mapping (readers keep the rows they read).
- `_where(clause: str) -> str` ([source](../../../../../src/learnloop/serve_eligibility.py), line 531)
- `_iso(moment: datetime) -> str` ([source](../../../../../src/learnloop/serve_eligibility.py), line 735)
- `_parsed(value: str) -> datetime | None` ([source](../../../../../src/learnloop/serve_eligibility.py), line 739)
- `_plus(stamp: str, delta: timedelta) -> str | None` ([source](../../../../../src/learnloop/serve_eligibility.py), line 747)
- `_ids(rows: Iterable[RevealRow]) -> tuple[str, ...]` ([source](../../../../../src/learnloop/serve_eligibility.py), line 904)
- `_shown(rows: Sequence[RevealRow]) -> str` ([source](../../../../../src/learnloop/serve_eligibility.py), line 911) — "its answer was shown (tutor answer at …)" for a refusal.
- `_decide_submit(inputs: EligibilityInputs, exposure: SubmitExposure, base: dict[str, Any]) -> EligibilityDecision` ([source](../../../../../src/learnloop/serve_eligibility.py), line 958)
- `_decide_cold_check(inputs: EligibilityInputs, exposure: SubmitExposure, base: dict[str, Any]) -> EligibilityDecision` ([source](../../../../../src/learnloop/serve_eligibility.py), line 999)
- `_decide_check_once(inputs: EligibilityInputs, exposure: SubmitExposure, base: dict[str, Any]) -> EligibilityDecision` ([source](../../../../../src/learnloop/serve_eligibility.py), line 1072) — A learner's "Check once" (daily-loop DL2) asks the cold check's question without a task: the same holds (:func:`cold_task_holds`, counted from the check's choice), the same standing exposure.

## Who imports or calls it

> [!note] Static evidence boundary
> “Calls” below means a direct call through a statically imported name that the AST can resolve. Registry, entry-point, reflection, and string-based dispatch can add runtime consumers.

- [[Reference/Modules/learnloop/adaptive_difficulty/serve_inputs|learnloop.adaptive_difficulty.serve_inputs]] — imports `EligibilityInputs`, `RevealRow`, `submit_exposure`; statically calls `EligibilityInputs`, `submit_exposure`
- [[Reference/Modules/learnloop/attempts/attempts|learnloop.attempts.attempts]] — imports `module`; statically calls `decide`, `gather`, `log_decision`, `submit_exposure`, `with_pending_writes`
- [[Reference/Modules/learnloop/attempts/coldness_receipt|learnloop.attempts.coldness_receipt]] — imports `ServingDraft`, `attempt_submission`, `draft_on`, `is_attributable`, `read_answer_shown`; statically calls `attempt_submission`, `draft_on`, `is_attributable`, `read_answer_shown`
- [[Reference/Modules/learnloop/attempts/delayed_check_exposure|learnloop.attempts.delayed_check_exposure]] — imports `AUTO_PRIME_REVEAL_THRESHOLD`, `disclosure_identity`, `is_own_disclosure`, `read_answer_shown`; statically calls `disclosure_identity`, `is_own_disclosure`, `read_answer_shown`
- [[Reference/Modules/learnloop/attempts/reveal_ledger|learnloop.attempts.reveal_ledger]] — imports `module`; statically calls `ServingDraft`, `attempt_submission`, `read_answer_shown`
- [[Reference/Modules/learnloop/cli/app|learnloop.cli.app]] — imports `module`; statically calls `log_decision`, `pending_writes`
- [[Reference/Modules/learnloop/content/pipeline/add_source|learnloop.content.pipeline.add_source]] — imports `COLD_FOLLOWUP_TASK_KINDS`
- [[Reference/Modules/learnloop/daily_plan/check_delivery|learnloop.daily_plan.check_delivery]] — imports `check_once_at_attempt`; statically calls `check_once_at_attempt`
- [[Reference/Modules/learnloop/daily_plan/engine|learnloop.daily_plan.engine]] — imports `module`
- [[Reference/Modules/learnloop/daily_plan/objective_inputs|learnloop.daily_plan.objective_inputs]] — imports `items_shown`; statically calls `items_shown`
- [[Reference/Modules/learnloop/daily_plan/put_off|learnloop.daily_plan.put_off]] — imports `cold_check_due_now`; statically calls `cold_check_due_now`
- [[Reference/Modules/learnloop/db/stores/practice_index|learnloop.db.stores.practice_index]] — imports `items_shown`; statically calls `items_shown`
- [[Reference/Modules/learnloop/db/stores/source_service|learnloop.db.stores.source_service]] — imports `items_shown`, `rows_shown`; statically calls `items_shown`, `rows_shown`
- [[Reference/Modules/learnloop/delayed_checks|learnloop.delayed_checks]] — imports `AUTO_PRIME_REVEAL_THRESHOLD`, `items_shown`; statically calls `items_shown`
- [[Reference/Modules/learnloop/diagnosis/probe_presentations|learnloop.diagnosis.probe_presentations]] — imports `module`; statically calls `decide`, `gather`, `log_decision`
- [[Reference/Modules/learnloop/diagnosis/quick_check|learnloop.diagnosis.quick_check]] — imports `module`; statically calls `decide`, `gather`, `log_decision`
- [[Reference/Modules/learnloop/diagnosis/remediation|learnloop.diagnosis.remediation]] — imports `COLD_CHECK_HELP_TAKEN`
- [[Reference/Modules/learnloop/diagnosis/text_gaps/provenance|learnloop.diagnosis.text_gaps.provenance]] — imports `shown_exists`; statically calls `shown_exists`
- [[Reference/Modules/learnloop/instructional/exposure|learnloop.instructional.exposure]] — imports `rows_shown`; statically calls `rows_shown`
- [[Reference/Modules/learnloop/instructional/reader_followups|learnloop.instructional.reader_followups]] — imports `rows_shown`; statically calls `rows_shown`
- [[Reference/Modules/learnloop/intent/inline_administration|learnloop.intent.inline_administration]] — imports `AUTO_PRIME_REVEAL_THRESHOLD`, `module`; statically calls `check_once_at_attempt`, `decide`, `gather`
- [[Reference/Modules/learnloop/learner/lesson_weight|learnloop.learner.lesson_weight]] — imports `shown_before_sql`; statically calls `shown_before_sql`
- [[Reference/Modules/learnloop/learner_context|learnloop.learner_context]] — imports `shown_exists`; statically calls `shown_exists`
- [[Reference/Modules/learnloop/learner_protection|learnloop.learner_protection]] — imports `COLD_FOLLOWUP_TASK_KINDS`
- [[Reference/Modules/learnloop/practice_index/retrieval|learnloop.practice_index.retrieval]] — imports `items_shown`; statically calls `items_shown`
- [[Reference/Modules/learnloop/scheduling/intent/followup_gate|learnloop.scheduling.intent.followup_gate]] — imports `COLD_RETRIEVAL_DELAY`
- [[Reference/Modules/learnloop/scheduling/intent/serving|learnloop.scheduling.intent.serving]] — imports `module`; statically calls `check_once_at_attempt`, `decide`, `gather`
- [[Reference/Modules/learnloop/scheduling/scheduler|learnloop.scheduling.scheduler]] — imports `ServingDraft`, `module`; statically calls `decide`, `gather`, `log_decision`, `read_answer_shown`, `retime`, `reveals_holding`
- [[Reference/Modules/learnloop/scheduling/serving_exclusions|learnloop.scheduling.serving_exclusions]] — imports `COLD_FOLLOWUP_TASK_KINDS`, `FollowupTask`
- [[Reference/Modules/learnloop/source_retrieval/deliverable_path|learnloop.source_retrieval.deliverable_path]] — imports `items_shown`; statically calls `items_shown`
- [[Reference/Modules/learnloop/substrate/intervention_outcomes|learnloop.substrate.intervention_outcomes]] — imports `answer_shown`, `is_attributable`; statically calls `answer_shown`, `is_attributable`
- [[Reference/Modules/learnloop/teacher/delayed|learnloop.teacher.delayed]] — imports `AUTO_PRIME_REVEAL_THRESHOLD`
- [[Reference/Modules/learnloop/teacher/delayed_generated|learnloop.teacher.delayed_generated]] — imports `AUTO_PRIME_REVEAL_THRESHOLD`
- [[Reference/Modules/learnloop/teacher/service|learnloop.teacher.service]] — imports `AUTO_PRIME_REVEAL_THRESHOLD`
- [[Reference/Modules/learnloop_sidecar/deferral_view|learnloop_sidecar.deferral_view]] — imports `ServingDraft`, `cold_check_due_now`, `draft_on`; statically calls `cold_check_due_now`, `draft_on`
- [[Reference/Modules/learnloop_sidecar/handlers/queue|learnloop_sidecar.handlers.queue]] — imports `module`

## Dependencies

### LearnLoop dependencies

- [[Reference/Modules/learnloop/reveal_coverage|learnloop.reveal_coverage]] — imports `ROUTINE_DISPLAY_COVERAGE`, `is_routine_display`, `routine_coverage_sql`, `routine_covered_from`, `routine_display_sql`, `routine_released_at`, `routine_row_covers`; calls `is_routine_display`, `routine_coverage_sql`, `routine_covered_from`, `routine_display_sql`, `routine_released_at`, `routine_row_covers`

### Platform and third-party dependencies

- Standard library: `__future__`, `collections`, `dataclasses`, `datetime`, `hashlib`, `json`, `logging`, `math`, `typing`
- Third party: none imported directly

## Larger workflow participation

Use this module in context through:

- [[Initialize a Vault]]
- [[Start a Learning Cycle]]

Static participation evidence comes from [[Reference/Modules/learnloop/adaptive_difficulty/serve_inputs|learnloop.adaptive_difficulty.serve_inputs]], [[Reference/Modules/learnloop/attempts/attempts|learnloop.attempts.attempts]], [[Reference/Modules/learnloop/attempts/coldness_receipt|learnloop.attempts.coldness_receipt]], [[Reference/Modules/learnloop/attempts/delayed_check_exposure|learnloop.attempts.delayed_check_exposure]], [[Reference/Modules/learnloop/attempts/reveal_ledger|learnloop.attempts.reveal_ledger]] and 31 more.

The workflow notes own end-to-end sequencing; this reference owns only the module-level source map, contracts, and change surface.

## Tests that define behavior

- [tests/not_right_now_helpers.py](../../../../../tests/not_right_now_helpers.py) — direct import
- [tests/test_check_view_veil.py](../../../../../tests/test_check_view_veil.py) — direct import
  - `test_a_measured_opening_below_the_cutoff_puts_the_check_on_its_hold_and_everything_returns`
  - `test_an_unmeasured_opening_makes_the_answer_practice_and_everything_returns`
- [tests/test_cold_retry_reschedule.py](../../../../../tests/test_cold_retry_reschedule.py) — direct import
  - `test_help_on_a_due_cold_retry_schedules_one_fresh_retry_on_another_surface`
- [tests/test_compare_methods.py](../../../../../tests/test_compare_methods.py) — direct import
  - `test_the_reveal_makes_the_cold_lane_treat_the_family_as_revealed_and_primes_the_next_attempt`
- [tests/test_forced_withdrawal_records.py](../../../../../tests/test_forced_withdrawal_records.py) — direct import
  - `test_a_cold_check_served_as_practice_or_displaced_leaves_a_record`
  - `test_the_builders_keep_ids_numbers_and_codes_only`
- [tests/test_ih3_teach_me_this.py](../../../../../tests/test_ih3_teach_me_this.py) — direct import
  - `test_gap_a_question_written_for_the_topic_before_a_lesson_on_it_is_still_admitted_on_your_own`
- [tests/test_intent_orchestrator_rulings.py](../../../../../tests/test_intent_orchestrator_rulings.py) — direct import
  - `test_r2_one_attributable_disclosure_function`
- [tests/test_k1_remediation_cold_reservation.py](../../../../../tests/test_k1_remediation_cold_reservation.py) — direct import
  - `test_a_cold_item_chosen_for_a_treatment_is_reserved_before_its_task_exists`
  - `test_a_withdrawn_cold_retry_with_no_replacement_releases_its_reservation`
  - `test_the_cold_task_kinds_are_defined_once`
  - `test_the_learner_initiated_selectors_keep_the_wider_reservation`
- [tests/test_not_right_now_refuses_a_deadline_check.py](../../../../../tests/test_not_right_now_refuses_a_deadline_check.py) — direct import
  - `test_a_check_not_yet_due_is_not_listed_as_held_back_by_its_drafts_own_key_display`
  - `test_a_frozen_self_grades_own_disclosure_is_judged_by_the_deferral_as_submit_judges_it`
  - `test_a_put_off_question_whose_check_falls_due_is_kept_by_the_plan_after_its_drafts_own_key_display`
  - `test_a_serve_after_a_frozen_self_grades_own_key_display_judges_the_check_as_submit_does`
- [tests/test_phone_continues_no_frozen_self_grade.py](../../../../../tests/test_phone_continues_no_frozen_self_grade.py) — direct import
  - `test_a_missing_trace_is_no_submission_of_a_disclosure`
- [tests/test_protection_surface_matrix.py](../../../../../tests/test_protection_surface_matrix.py) — direct import
- [tests/test_reader_ca2_one_ask.py](../../../../../tests/test_reader_ca2_one_ask.py) — direct import
  - `test_a_hinted_cold_check_converts`
  - `test_without_help_the_cold_rules_are_unchanged`
- [tests/test_reader_rd7a_inline_checks.py](../../../../../tests/test_reader_rd7a_inline_checks.py) — direct import
  - `test_opening_a_notes_veil_reads_no_note_and_says_so_in_the_receipt`
  - `test_rd7_20_a_subthreshold_opening_holds_the_check_and_the_reply_says_so`
  - `test_rd7_3_leaving_for_an_unveiled_surface_is_an_unmeasured_opening`
  - `test_rd7_62_another_request_adopting_the_open_check_records_the_gap_and_the_same_request_does_not`
  - `test_rd7_65_an_opening_is_charged_to_a_candidate_made_after_begin`
  - `test_rd7_7_an_opening_nothing_can_measure_is_charged_and_says_so_before`
- [tests/test_reader_workbench_rw2a.py](../../../../../tests/test_reader_workbench_rw2a.py) — direct import
  - `test_a_workbench_submit_asks_the_same_eligibility_decision_as_every_submit`
- [tests/test_reveal_read_identity.py](../../../../../tests/test_reveal_read_identity.py) — direct import
  - `test_the_synthetic_ledger_holds_one_row_per_kind_and_both_sides_of_the_cutoff`
- [tests/test_serve_eligibility.py](../../../../../tests/test_serve_eligibility.py) — direct import
  - `test_a_learners_pick_of_a_cold_check_submit_would_prime_is_served_as_practice`
  - `test_every_serve_agrees_with_submit_at_the_same_instant`
  - `test_q33_the_bounded_window_also_bounds_the_last_attempt`
  - `test_submit_exposure_is_the_sql_total_row_for_row`
  - `test_submit_refusal_names_the_change_since_the_serve`
  - `test_the_12_9_reproduction_is_served_as_practice_and_its_check_withdrawn`
  - `test_the_cold_delay_is_the_remediation_delay_and_the_constants_are_one`
  - `test_the_queue_serves_a_cold_retry_submit_would_prime_as_practice_and_ends_it_honestly`
- [tests/test_serve_eligibility_review.py](../../../../../tests/test_serve_eligibility_review.py) — direct import
  - `test_a_cold_check_on_a_direct_open_is_withdrawn_when_its_item_can_no_longer_take_it_cold`
  - `test_f1_the_decision_refuses_any_primed_draft_and_names_its_provenance`
  - `test_f2_a_certification_probe_whose_answer_was_shown_expires_unmeasured`
  - `test_f2_a_non_persisting_read_withdraws_nothing`
  - `test_f2_every_open_cold_check_on_an_item_whose_answer_stands_is_withdrawn`
  - `test_f3_a_cold_check_is_never_served_on_an_item_practised_since_it_was_set`
  - `test_f3_a_delayed_open_and_submit_after_a_withdrawing_build_are_plain_practice`
  - `test_f5_a_withdrawal_racing_a_consume_leaves_the_consume_time_disposition_free`
- [tests/test_serving_draft_exemption.py](../../../../../tests/test_serving_draft_exemption.py) — direct import
  - `test_a_draft_that_is_not_the_frozen_one_exempts_nothing`
  - `test_a_plan_pick_names_its_sessions_draft`
  - `test_another_reveal_in_the_window_still_holds_the_check`
- [tests/test_teacher_te6_retry_and_exposure.py](../../../../../tests/test_teacher_te6_retry_and_exposure.py) — direct import
  - `test_a_recorded_exposure_holds_in_the_answers_transaction`
- [tests/test_ux_phase4_feedback.py](../../../../../tests/test_ux_phase4_feedback.py) — direct import

## Modification guidance

- Make changes here when the responsibility remains serve eligibility within learnloop; otherwise move the behavior to its owning boundary.
- Run the directly importing tests below, then the architecture/import-linter checks when imports or public ownership change.
- Treat `__all__` as an intentional compatibility surface and update consumers and documentation when it changes.

### Regeneration and review checklist

1. Modify [src/learnloop/serve_eligibility.py](../../../../../src/learnloop/serve_eligibility.py) and its owning tests.
2. Regenerate [[Module Catalog]] so imports, symbols, source provenance, and test anchors remain current.
3. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_validate.py`.
4. If ownership or workflow behavior changed, update the linked canonical concept or workflow note—not a duplicate explanation here.
