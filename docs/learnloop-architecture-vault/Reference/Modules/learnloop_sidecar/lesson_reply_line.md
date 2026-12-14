---
title: "learnloop_sidecar.lesson_reply_line"
type: "module-reference"
status: "current"
refactor_status: "ACTIVE"
version: "1.0.0"
source_path: "src/learnloop_sidecar/lesson_reply_line.py"
source_paths:
  - "src/learnloop_sidecar/lesson_reply_line.py"
generated: true
generated_at: "2026-11-02"
package: "learnloop_sidecar"
layer: "adapter"
concepts:
  - "Architecture Overview"
workflows:
  - "Initialize a Vault"
  - "Start a Learning Cycle"
  - "Import Canonical Sources"
  - "Process Model Output"
  - "Inspect Persistent State"
aliases:
  - "learnloop_sidecar.lesson_reply_line module"
  - "src/learnloop_sidecar/lesson_reply_line.py"
tags:
  - "docs/module"
  - "architecture/reference"
  - "refactor/active"
  - "layer/adapter"
  - "package/learnloop-sidecar"
---

# `learnloop_sidecar.lesson_reply_line`

> [!info] Generated source reference
> Facts in this note are generated from the Python AST and repository tests, at the commit in [[Reference/_generated|Generated Reference Provenance]]. Purpose and change guidance are conservative inferences from those facts. Regenerate with `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_generate.py`; do not hand-edit generated sections.

Up: [[Reference/Modules/learnloop_sidecar/_package|learnloop_sidecar]] · Root: [[Module Catalog]] · Jump to [[#Public API|API]], [[#Who imports or calls it|callers]], [[#Tests that define behavior|tests]], or [[#Modification guidance|change guidance]].

## Why this module exists

`learnloop_sidecar.lesson_reply_line` exists within [[Reference/Modules/learnloop_sidecar/_package|learnloop_sidecar]] to own the behavior summarized by its module contract: The practice screen's "a new lesson reply covers this" line, and the server sentences it rewords.

The authoritative system-level explanation remains in [[Architecture Overview]]; this note records where this source module participates rather than restating those concepts.

^module-purpose

## Source facts

| Fact | Value |
|---|---|
| Source | [src/learnloop_sidecar/lesson_reply_line.py](../../../../../src/learnloop_sidecar/lesson_reply_line.py) |
| Source lines | 180 |
| Owning package | [[Reference/Modules/learnloop_sidecar/_package|learnloop_sidecar]] |
| Architecture layer | `adapter` |
| Refactor status | `ACTIVE` |

## Public API

- `a_check_is_open(repository: Any) -> bool` ([source](../../../../../src/learnloop_sidecar/lesson_reply_line.py), line 42) — Whether an inline check is being taken now.
- `covered_now(vault: Any, repository: Any, practice_item_id: str, *, session_id: str | None, at: str | None=None) -> bool | None` ([source](../../../../../src/learnloop_sidecar/lesson_reply_line.py), line 75) — Whether unopened lesson replies alone make an answer on the item practice now: True or False when that was established, None when it cannot be said (an inline check is open, so the goal lens may hold the reply's lesson, and nothing about the reply may be said either way).
- `covered_by_new_replies(vault: Any, repository: Any, practice_item_id: str, *, session_id: str | None, at: str | None=None) -> bool` ([source](../../../../../src/learnloop_sidecar/lesson_reply_line.py), line 90) — :func:`covered_now` for the serve, where anything short of an established yes says no: the line is optional and must never cost the serve that carries it, and the serve's own sentences then stand as the decision gave them.
- `randomized_check(vault: Any, repository: Any, practice_item_id: str, *, presentation_id: str | None) -> bool` ([source](../../../../../src/learnloop_sidecar/lesson_reply_line.py), line 102) — Whether the item is the day's randomized check.
- `excluded(item: Any, *, assessment_hold: Any, intent_check: Mapping[str, Any] | None, cold_followup: bool, no_help: bool, diagnostic: bool) -> bool` ([source](../../../../../src/learnloop_sidecar/lesson_reply_line.py), line 115) — Whether this screen is not one the line belongs on (module docstring).
- `diagnostic_presentation(vault: Any, repository: Any, item: Any, *, session_id: str | None) -> bool` ([source](../../../../../src/learnloop_sidecar/lesson_reply_line.py), line 124) — Whether opening this item now serves it, or may serve it, as a diagnostic short check.
- `worded(line: bool, *, intent_check: Mapping[str, Any] | None, eligibility: Mapping[str, Any] | None) -> tuple[Mapping[str, Any] | None, Mapping[str, Any] | None]` ([source](../../../../../src/learnloop_sidecar/lesson_reply_line.py), line 161) — The serve's two sentences that can name a new lesson reply, worded for ``line``: the Check once made practice banner and the withdrawn cold follow-up's message.

### Module constants

- `LOG` ([src/learnloop_sidecar/lesson_reply_line.py](../../../../../src/learnloop_sidecar/lesson_reply_line.py), line 34)
- `LESSON_REPLY_WITHDRAWN_MESSAGE` ([src/learnloop_sidecar/lesson_reply_line.py](../../../../../src/learnloop_sidecar/lesson_reply_line.py), line 39)

### Explicit exports

`__all__` declares:

- `LESSON_REPLY_WITHDRAWN_MESSAGE`
- `a_check_is_open`
- `covered_by_new_replies`
- `covered_now`
- `diagnostic_presentation`
- `excluded`
- `randomized_check`
- `worded`

## Internal implementation anchors

- `_lesson_rows_since_last_attempt(repository: Any, practice_item_id: str) -> bool` ([source](../../../../../src/learnloop_sidecar/lesson_reply_line.py), line 53) — A cheap first look: does the item have any lesson display since its last attempt?
- `_inputs(vault: Any, repository: Any, practice_item_id: str, *, session_id: str | None, at: str) -> Any` ([source](../../../../../src/learnloop_sidecar/lesson_reply_line.py), line 64)

## Who imports or calls it

> [!note] Static evidence boundary
> “Calls” below means a direct call through a statically imported name that the AST can resolve. Registry, entry-point, reflection, and string-based dispatch can add runtime consumers.

- [[Reference/Modules/learnloop_sidecar/handlers/practice|learnloop_sidecar.handlers.practice]] — imports `module`; statically calls `covered_by_new_replies`, `covered_now`, `diagnostic_presentation`, `excluded`, `randomized_check`, `worded`
- [[Reference/Modules/learnloop_sidecar/handlers/serializers|learnloop_sidecar.handlers.serializers]] — imports `a_check_is_open`; statically calls `a_check_is_open`

## Dependencies

### LearnLoop dependencies

- [[Reference/Modules/learnloop/attempts/lesson_priming|learnloop.attempts.lesson_priming]] — imports `module`; calls `sufficient_alone`
- [[Reference/Modules/learnloop/attempts/reveal_ledger|learnloop.attempts.reveal_ledger]] — imports `serving_draft`; calls `serving_draft`
- [[Reference/Modules/learnloop/clock|learnloop.clock]] — imports `utc_now_iso`; calls `utc_now_iso`
- [[Reference/Modules/learnloop/daily_plan/engine|learnloop.daily_plan.engine]] — imports `PlanEnv`, `open_randomized_check`; calls `PlanEnv`, `open_randomized_check`
- [[Reference/Modules/learnloop/db/stores/check_administrations|learnloop.db.stores.check_administrations]] — imports `module`; calls `open_commitments`
- [[Reference/Modules/learnloop/diagnosis/probe_episodes|learnloop.diagnosis.probe_episodes]] — imports `router_selected_episode`; calls `router_selected_episode`
- [[Reference/Modules/learnloop/diagnosis/probe_presentations|learnloop.diagnosis.probe_presentations]] — imports `OTHER_SESSION`, `committed_presentation_for_open`, `probe_eligibility`; calls `committed_presentation_for_open`, `probe_eligibility`
- [[Reference/Modules/learnloop/intent/checks|learnloop.intent.checks]] — imports `LESSON_REPLY_PRACTICE_BANNER`, `PRACTICE_BANNER`
- [[Reference/Modules/learnloop/placement/state|learnloop.placement.state]] — imports `episode_ignored`; calls `episode_ignored`
- [[Reference/Modules/learnloop/serve_eligibility|learnloop.serve_eligibility]] — imports `module`; calls `gather`

### Platform and third-party dependencies

- Standard library: `__future__`, `collections`, `logging`, `typing`
- Third party: none imported directly

## Larger workflow participation

Use this module in context through:

- [[Initialize a Vault]]
- [[Start a Learning Cycle]]
- [[Import Canonical Sources]]
- [[Process Model Output]]
- [[Inspect Persistent State]]

Static participation evidence comes from [[Reference/Modules/learnloop_sidecar/handlers/practice|learnloop_sidecar.handlers.practice]], [[Reference/Modules/learnloop_sidecar/handlers/serializers|learnloop_sidecar.handlers.serializers]].

The workflow notes own end-to-end sequencing; this reference owns only the module-level source map, contracts, and change surface.

## Tests that define behavior

- [tests/test_lesson_reply_phone_host.py](../../../../../tests/test_lesson_reply_phone_host.py) — direct import
  - `test_the_question_screens_reread_through_the_phone_host_is_read_only_and_protected`
- [tests/test_lesson_reply_priming.py](../../../../../tests/test_lesson_reply_priming.py) — direct import
  - `test_a_failing_read_never_fails_the_serve_or_the_re_read`
  - `test_a_short_check_served_through_the_desktops_item_serve_gets_no_line_and_no_reworded_banner`
  - `test_no_practice_line_for_a_held_lesson_an_exam_a_short_check_or_the_randomized_check`
  - `test_the_check_once_banner_and_the_withdrawal_message_name_a_lesson_reply_only_when_sufficient_alone`
  - `test_the_re_read_words_the_check_once_banner_for_its_answer_now_both_ways`
  - `test_the_shared_wording_goes_both_ways_and_leaves_other_sentences_alone`

## Modification guidance

- Change request/response adaptation or presentation here. Put reusable learning policy in its domain package, not in the adapter.
- Run the directly importing tests below, then the architecture/import-linter checks when imports or public ownership change.
- Treat `__all__` as an intentional compatibility surface and update consumers and documentation when it changes.

### Regeneration and review checklist

1. Modify [src/learnloop_sidecar/lesson_reply_line.py](../../../../../src/learnloop_sidecar/lesson_reply_line.py) and its owning tests.
2. Regenerate [[Module Catalog]] so imports, symbols, source provenance, and test anchors remain current.
3. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_validate.py`.
4. If ownership or workflow behavior changed, update the linked canonical concept or workflow note—not a duplicate explanation here.
