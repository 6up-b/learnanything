---
title: "learnloop.companion.hunch"
type: "module-reference"
status: "current"
refactor_status: "ACTIVE"
version: "1.0.0"
source_path: "src/learnloop/companion/hunch.py"
source_paths:
  - "src/learnloop/companion/hunch.py"
generated: true
generated_at: "2026-11-02"
package: "learnloop.companion"
layer: "domain"
concepts:
  - "Architecture Overview"
workflows:
  - "Initialize a Vault"
  - "Start a Learning Cycle"
aliases:
  - "learnloop.companion.hunch module"
  - "src/learnloop/companion/hunch.py"
tags:
  - "docs/module"
  - "architecture/reference"
  - "refactor/active"
  - "layer/domain"
  - "package/learnloop-companion"
---

# `learnloop.companion.hunch`

> [!info] Generated source reference
> Facts in this note are generated from the Python AST and repository tests, at the commit in [[Reference/_generated|Generated Reference Provenance]]. Purpose and change guidance are conservative inferences from those facts. Regenerate with `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_generate.py`; do not hand-edit generated sections.

Up: [[Reference/Modules/learnloop/companion/_package|learnloop.companion]] · Root: [[Module Catalog]] · Jump to [[#Public API|API]], [[#Who imports or calls it|callers]], [[#Tests that define behavior|tests]], or [[#Modification guidance|change guidance]].

## Why this module exists

`learnloop.companion.hunch` exists within [[Reference/Modules/learnloop/companion/_package|learnloop.companion]] to own the behavior summarized by its module contract: Companion pre-reveal hunch (DA2) & post-answer autobiographical Motivation Anchors (DA8).

The authoritative system-level explanation remains in [[Architecture Overview]]; this note records where this source module participates rather than restating those concepts.

^module-purpose

## Source facts

| Fact | Value |
|---|---|
| Source | [src/learnloop/companion/hunch.py](../../../../../../src/learnloop/companion/hunch.py) |
| Source lines | 377 |
| Owning package | [[Reference/Modules/learnloop/companion/_package|learnloop.companion]] |
| Architecture layer | `domain` |
| Refactor status | `ACTIVE` |

## Public API

- `validate_learner_hunch(raw: str | None) -> str | None` ([source](../../../../../../src/learnloop/companion/hunch.py), line 40) — Normalize and validate an optional 1-line pre-reveal learner hunch.
- `format_question_with_hunch(question_md: str, learner_hunch: str | None) -> str` ([source](../../../../../../src/learnloop/companion/hunch.py), line 53) — Attach the learner's pre-reveal hunch to the Companion prompt context (never the blind grader).
- `record_exchange_context(repository: Any, *, question_event_id: str, surface: str, desk_id: str | None=None, window_spec: Mapping[str, Any] | None=None, pad_block_ids: Sequence[str] | None=None, goal_id: str | None=None, learner_hunch: str | None=None, pinned_span_ids: Sequence[str] | None=None, recent_symbol_lookups: Sequence[str] | None=None, motivation_excerpt: str | None=None, clock: Clock | None=None) -> bool` ([source](../../../../../../src/learnloop/companion/hunch.py), line 65) — Record where a companion exchange was asked plus WB3 hunch/pin/symbol/motivation context.
- `answered_this_serving(connection: sqlite3.Connection, practice_item_id: str, attempt_id: str | None, *, order: AttemptOrder=LEGACY_ORDER) -> bool` ([source](../../../../../../src/learnloop/companion/hunch.py), line 158) — Whether the vault holds ``attempt_id`` as the learner's answer to the current serving of the item.
- `get_motivation_anchor(connection: sqlite3.Connection, practice_item_id: str, *, attempt_id: str | None, vault: Any | None=None, is_user_authored: bool | None=None, is_goal_linked: bool | None=None) -> dict[str, Any] | None` ([source](../../../../../../src/learnloop/companion/hunch.py), line 236) — Return the optional post-answer autobiographical Motivation Anchor for an item.

### Module constants

- `MAX_HUNCH_CHARS` ([src/learnloop/companion/hunch.py](../../../../../../src/learnloop/companion/hunch.py), line 23)
- `MAX_PINNED_SPANS` ([src/learnloop/companion/hunch.py](../../../../../../src/learnloop/companion/hunch.py), line 24)
- `MAX_RECENT_SYMBOLS` ([src/learnloop/companion/hunch.py](../../../../../../src/learnloop/companion/hunch.py), line 25)
- `MAX_MOTIVATION_EXCERPT_CHARS` ([src/learnloop/companion/hunch.py](../../../../../../src/learnloop/companion/hunch.py), line 26)
- `LIVE` ([src/learnloop/companion/hunch.py](../../../../../../src/learnloop/companion/hunch.py), line 27)
- `_SERVINGS` ([src/learnloop/companion/hunch.py](../../../../../../src/learnloop/companion/hunch.py), line 151)

### Explicit exports

`__all__` declares:

- `MAX_HUNCH_CHARS`
- `MAX_MOTIVATION_EXCERPT_CHARS`
- `MAX_PINNED_SPANS`
- `MAX_RECENT_SYMBOLS`
- `format_question_with_hunch`
- `get_motivation_anchor`
- `record_exchange_context`
- `validate_learner_hunch`

## Internal implementation anchors

- `_table_exists(connection: sqlite3.Connection, table: str) -> bool` ([source](../../../../../../src/learnloop/companion/hunch.py), line 30)
- `_item_eligibility_from_vault(vault: Any | None, practice_item_id: str) -> tuple[bool, bool, str | None]` ([source](../../../../../../src/learnloop/companion/hunch.py), line 126) — Inspect optional vault metadata for user-authorship or goal/Quest linkage.
- `_newer_attempt(connection: sqlite3.Connection, practice_item_id: str, position: tuple[str, str], order: AttemptOrder) -> bool` ([source](../../../../../../src/learnloop/companion/hunch.py), line 204)
- `_drafting_elsewhere(connection: sqlite3.Connection, practice_item_id: str, own_submission: Any) -> bool` ([source](../../../../../../src/learnloop/companion/hunch.py), line 214)

## Who imports or calls it

> [!note] Static evidence boundary
> “Calls” below means a direct call through a statically imported name that the AST can resolve. Registry, entry-point, reflection, and string-based dispatch can add runtime consumers.

- [[Reference/Modules/learnloop_sidecar/handlers/adherence|learnloop_sidecar.handlers.adherence]] — imports `get_motivation_anchor`; statically calls `get_motivation_anchor`
- [[Reference/Modules/learnloop_sidecar/handlers/companion_ask|learnloop_sidecar.handlers.companion_ask]] — imports `MAX_HUNCH_CHARS`, `MAX_PINNED_SPANS`, `MAX_RECENT_SYMBOLS`, `format_question_with_hunch`, `record_exchange_context`, `validate_learner_hunch`; statically calls `format_question_with_hunch`, `record_exchange_context`, `validate_learner_hunch`

## Dependencies

### LearnLoop dependencies

- [[Reference/Modules/learnloop/clock|learnloop.clock]] — imports `Clock`, `utc_now_iso`; calls `utc_now_iso`
- [[Reference/Modules/learnloop/db/attempt_order|learnloop.db.attempt_order]] — imports `AttemptOrder`, `LEGACY_ORDER`, `attempt_order_for`; calls `attempt_order_for`

### Platform and third-party dependencies

- Standard library: `__future__`, `collections`, `json`, `sqlite3`, `typing`
- Third party: none imported directly

## Larger workflow participation

Use this module in context through:

- [[Initialize a Vault]]
- [[Start a Learning Cycle]]

Static participation evidence comes from [[Reference/Modules/learnloop_sidecar/handlers/adherence|learnloop_sidecar.handlers.adherence]], [[Reference/Modules/learnloop_sidecar/handlers/companion_ask|learnloop_sidecar.handlers.companion_ask]].

The workflow notes own end-to-end sequencing; this reference owns only the module-level source map, contracts, and change surface.

## Tests that define behavior

- [tests/test_motivation_anchor_waits_for_a_recorded_answer.py](../../../../../../tests/test_motivation_anchor_waits_for_a_recorded_answer.py) — direct import
  - `test_a_direct_open_with_another_draft_in_progress_withholds_it`
  - `test_a_newer_answer_in_the_same_second_withholds_the_older`
  - `test_a_queue_serving_since_the_answer_withholds_it`
  - `test_a_serving_in_the_same_second_that_is_not_the_answers_own_withholds_it`
  - `test_an_answer_to_another_question_does_not_count`
  - `test_an_ended_sessions_leftover_draft_never_withholds_it`
  - `test_an_inline_administration_since_the_answer_withholds_it`
  - `test_an_open_probe_presentation_of_the_item_withholds_it`
  - `test_an_open_protected_administration_of_the_item_withholds_it`
  - `test_no_recorded_answer_no_anchor`
  - `test_served_again_since_the_answer_the_anchor_waits_for_the_new_one`
  - `test_the_answer_to_this_serving_shows_the_anchor`
  - `test_the_answers_own_serving_in_the_same_second_shows_it`
  - `test_the_newest_answer_is_the_ledgers_newest_not_the_last_row_written`
- [tests/test_wb3_adherence_and_practice.py](../../../../../../tests/test_wb3_adherence_and_practice.py) — direct import
  - `test_hunch_validation_and_formatting`
  - `test_motivation_anchor_hidden_pre_answer_and_strictly_scoped`

## Modification guidance

- Make changes here when the responsibility remains hunch within learnloop.companion; otherwise move the behavior to its owning boundary.
- Run the directly importing tests below, then the architecture/import-linter checks when imports or public ownership change.
- Treat `__all__` as an intentional compatibility surface and update consumers and documentation when it changes.

### Regeneration and review checklist

1. Modify [src/learnloop/companion/hunch.py](../../../../../../src/learnloop/companion/hunch.py) and its owning tests.
2. Regenerate [[Module Catalog]] so imports, symbols, source provenance, and test anchors remain current.
3. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_validate.py`.
4. If ownership or workflow behavior changed, update the linked canonical concept or workflow note—not a duplicate explanation here.
