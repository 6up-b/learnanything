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
| Source lines | 95 |
| Owning package | [[Reference/Modules/learnloop_sidecar/_package|learnloop_sidecar]] |
| Architecture layer | `adapter` |
| Refactor status | `ACTIVE` |

## Public API

- `a_check_is_open(repository: Any) -> bool` ([source](../../../../../src/learnloop_sidecar/lesson_reply_line.py), line 36) — Whether an inline check is being taken now.
- `covered_by_new_replies(vault: Any, repository: Any, practice_item_id: str, *, session_id: str | None, at: str | None=None) -> bool` ([source](../../../../../src/learnloop_sidecar/lesson_reply_line.py), line 69) — Whether unopened lesson replies alone make an answer on the item practice now, with no check open that could hold their lesson.
- `excluded(item: Any, *, assessment_hold: Any, intent_check: Mapping[str, Any] | None, cold_followup: bool, no_help: bool) -> bool` ([source](../../../../../src/learnloop_sidecar/lesson_reply_line.py), line 86) — Whether this screen is not one the line belongs on (module docstring).

### Module constants

- `LOG` ([src/learnloop_sidecar/lesson_reply_line.py](../../../../../src/learnloop_sidecar/lesson_reply_line.py), line 33)

### Explicit exports

`__all__` declares:

- `a_check_is_open`
- `covered_by_new_replies`
- `excluded`

## Internal implementation anchors

- `_lesson_rows_since_last_attempt(repository: Any, practice_item_id: str) -> bool` ([source](../../../../../src/learnloop_sidecar/lesson_reply_line.py), line 47) — A cheap first look: does the item have any lesson display since its last attempt?
- `_inputs(vault: Any, repository: Any, practice_item_id: str, *, session_id: str | None, at: str) -> Any` ([source](../../../../../src/learnloop_sidecar/lesson_reply_line.py), line 58)

## Who imports or calls it

> [!note] Static evidence boundary
> “Calls” below means a direct call through a statically imported name that the AST can resolve. Registry, entry-point, reflection, and string-based dispatch can add runtime consumers.

- [[Reference/Modules/learnloop_sidecar/handlers/practice|learnloop_sidecar.handlers.practice]] — imports `module`; statically calls `covered_by_new_replies`, `excluded`
- [[Reference/Modules/learnloop_sidecar/handlers/serializers|learnloop_sidecar.handlers.serializers]] — imports `a_check_is_open`; statically calls `a_check_is_open`

## Dependencies

### LearnLoop dependencies

- [[Reference/Modules/learnloop/attempts/lesson_priming|learnloop.attempts.lesson_priming]] — imports `module`; calls `sufficient_alone`
- [[Reference/Modules/learnloop/attempts/reveal_ledger|learnloop.attempts.reveal_ledger]] — imports `serving_draft`; calls `serving_draft`
- [[Reference/Modules/learnloop/clock|learnloop.clock]] — imports `utc_now_iso`; calls `utc_now_iso`
- [[Reference/Modules/learnloop/db/stores/check_administrations|learnloop.db.stores.check_administrations]] — imports `module`; calls `open_commitments`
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

- [tests/test_lesson_reply_priming.py](../../../../../tests/test_lesson_reply_priming.py) — direct import
  - `test_a_failing_read_never_fails_the_serve_or_the_re_read`
  - `test_no_practice_line_for_a_held_lesson_an_exam_a_short_check_or_the_randomized_check`

## Modification guidance

- Change request/response adaptation or presentation here. Put reusable learning policy in its domain package, not in the adapter.
- Run the directly importing tests below, then the architecture/import-linter checks when imports or public ownership change.
- Treat `__all__` as an intentional compatibility surface and update consumers and documentation when it changes.

### Regeneration and review checklist

1. Modify [src/learnloop_sidecar/lesson_reply_line.py](../../../../../src/learnloop_sidecar/lesson_reply_line.py) and its owning tests.
2. Regenerate [[Module Catalog]] so imports, symbols, source provenance, and test anchors remain current.
3. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_validate.py`.
4. If ownership or workflow behavior changed, update the linked canonical concept or workflow note—not a duplicate explanation here.
