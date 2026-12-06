---
title: "learnloop.intent.check_view"
type: "module-reference"
status: "current"
refactor_status: "ACTIVE"
version: "1.0.0"
source_path: "src/learnloop/intent/check_view.py"
source_paths:
  - "src/learnloop/intent/check_view.py"
generated: true
generated_at: "2026-11-02"
package: "learnloop.intent"
layer: "domain"
concepts:
  - "Architecture Overview"
workflows:
  - "Initialize a Vault"
  - "Start a Learning Cycle"
aliases:
  - "learnloop.intent.check_view module"
  - "src/learnloop/intent/check_view.py"
tags:
  - "docs/module"
  - "architecture/reference"
  - "refactor/active"
  - "layer/domain"
  - "package/learnloop-intent"
---

# `learnloop.intent.check_view`

> [!info] Generated source reference
> Facts in this note are generated from the Python AST and repository tests, at the commit in [[Reference/_generated|Generated Reference Provenance]]. Purpose and change guidance are conservative inferences from those facts. Regenerate with `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_generate.py`; do not hand-edit generated sections.

Up: [[Reference/Modules/learnloop/intent/_package|learnloop.intent]] · Root: [[Module Catalog]] · Jump to [[#Public API|API]], [[#Who imports or calls it|callers]], [[#Tests that define behavior|tests]], or [[#Modification guidance|change guidance]].

## Why this module exists

`learnloop.intent.check_view` exists within [[Reference/Modules/learnloop/intent/_package|learnloop.intent]] to own the behavior summarized by its module contract: What a read may return while an inline check is open and its answer can still be cold (the check's view).

The authoritative system-level explanation remains in [[Architecture Overview]]; this note records where this source module participates rather than restating those concepts.

^module-purpose

## Source facts

| Fact | Value |
|---|---|
| Source | [src/learnloop/intent/check_view.py](../../../../../../src/learnloop/intent/check_view.py) |
| Source lines | 264 |
| Owning package | [[Reference/Modules/learnloop/intent/_package|learnloop.intent]] |
| Architecture layer | `domain` |
| Refactor status | `ACTIVE` |

## Public API

- `digest(text: str) -> str` ([source](../../../../../../src/learnloop/intent/check_view.py), line 54) — The fingerprint a grant keeps of the words it measured (what was shown is exactly what was measured).
- `exchange_text(question_md: Any, answer_md: Any) -> str` ([source](../../../../../../src/learnloop/intent/check_view.py), line 60) — An exchange's words as an opening measures them and a grant fingerprints them.
- `class Grants` ([source](../../../../../../src/learnloop/intent/check_view.py), line 67) — What openings measured and so may be sent while the check is cold.
  - `of(cls, exposure: Iterable[Mapping[str, Any]]) -> Grants` (line 77; public)
- `class GiveAway` ([source](../../../../../../src/learnloop/intent/check_view.py), line 89) — The book passages a cold check's answer may be read from, before any model judges passages: the candidates' recorded provenance, the commitment's anchors, the book's recorded solution to an imported exercise, the sections judged to treat the check's learning objects and their ho…
  - `__init__(self, repository: Any, *, learning_object_ids: Sequence[str], exact: Iterable[tuple[str, str]], covered: Covered) -> None` (line 96; internal)
  - `fell_back(self) -> bool` (line 112; public) — Whether some reading is held whole because coverage could not say which of its passages matter.
  - `veiled(self, extraction_id: str, span_id: str) -> bool` (line 117; public)
- `class CheckView` ([source](../../../../../../src/learnloop/intent/check_view.py), line 128)
  - `cold(self) -> bool` (line 136; public)
  - `passage_hidden(self, extraction_id: str, span_id: str) -> bool` (line 139; public) — A book passage this read must not send (in the give-away set, not opened).
  - `block_shown(self, block_id: str, body_md: Any, written_at: Any=None) -> bool` (line 148; public) — A pad block's words may be sent: nothing is held, an opening measured exactly these words, or the learner wrote them during this check (their own words now, not something read before it).
- `open_administration(repository: Any) -> dict[str, Any] | None` ([source](../../../../../../src/learnloop/intent/check_view.py), line 163) — The open inline administration, or None (no table yet: none).
- `check_state(vault: Any, repository: Any, commitment_id: str, *, clock: Clock | None=None) -> Any` ([source](../../../../../../src/learnloop/intent/check_view.py), line 170) — The check's serving state now (``CheckState``), or None when it is no pending check.
- `view(vault: Any, repository: Any, *, covered: Covered, clock: Clock | None=None, admin: Mapping[str, Any] | None=None) -> CheckView` ([source](../../../../../../src/learnloop/intent/check_view.py), line 179) — The check's view now (module docstring).
- `give_away_for(vault: Any, repository: Any, admin: Mapping[str, Any] | None, check: Any, *, covered: Covered) -> GiveAway` ([source](../../../../../../src/learnloop/intent/check_view.py), line 197) — The give-away set of a check, from its current candidates (and the ones its administration froze).
- `item_source_spans(vault: Any, item_ids: Iterable[str]) -> set[tuple[str, str]]` ([source](../../../../../../src/learnloop/intent/check_view.py), line 222) — The (extraction, span) pairs each item was written from (its recorded provenance); none for hand-authored ones.
- `book_solution_spans(repository: Any, item_ids: Sequence[str]) -> set[tuple[str, str]]` ([source](../../../../../../src/learnloop/intent/check_view.py), line 237) — The book's own solution an imported exercise's key check recorded, for each item imported from a book.

### Module constants

- `NONE` ([src/learnloop/intent/check_view.py](../../../../../../src/learnloop/intent/check_view.py), line 43)
- `COLD` ([src/learnloop/intent/check_view.py](../../../../../../src/learnloop/intent/check_view.py), line 45)
- `PRACTICE` ([src/learnloop/intent/check_view.py](../../../../../../src/learnloop/intent/check_view.py), line 47)
- `NO_CHECK` ([src/learnloop/intent/check_view.py](../../../../../../src/learnloop/intent/check_view.py), line 160)

### Explicit exports

`__all__` declares:

- `COLD`
- `CheckView`
- `Covered`
- `GiveAway`
- `Grants`
- `NONE`
- `NO_CHECK`
- `PRACTICE`
- `book_solution_spans`
- `check_state`
- `digest`
- `exchange_text`
- `give_away_for`
- `item_source_spans`
- `open_administration`
- `view`

## Internal implementation anchors

- `_commitment_learning_objects(repository: Any, commitment_id: str) -> set[str]` ([source](../../../../../../src/learnloop/intent/check_view.py), line 214)

## Who imports or calls it

> [!note] Static evidence boundary
> “Calls” below means a direct call through a statically imported name that the AST can resolve. Registry, entry-point, reflection, and string-based dispatch can add runtime consumers.

- [[Reference/Modules/learnloop/intent/inline_administration|learnloop.intent.inline_administration]] — imports `GiveAway`, `book_solution_spans`, `digest`, `exchange_text`, `item_source_spans`; statically calls `GiveAway`, `book_solution_spans`, `digest`, `exchange_text`, `item_source_spans`
- [[Reference/Modules/learnloop_sidecar/check_door|learnloop_sidecar.check_door]] — imports `module`; statically calls `open_administration`, `view`

## Dependencies

### LearnLoop dependencies

- [[Reference/Modules/learnloop/algorithm_versions|learnloop.algorithm_versions]] — imports `inline_checks_on`; calls `inline_checks_on`
- [[Reference/Modules/learnloop/clock|learnloop.clock]] — imports `Clock`, `SystemClock`; calls `SystemClock`
- [[Reference/Modules/learnloop/db/stores/check_administrations|learnloop.db.stores.check_administrations]] — imports `module`; calls `open_administration`, `table_present`
- [[Reference/Modules/learnloop/intent/inline_administration|learnloop.intent.inline_administration]] — imports `host_places`; calls `host_places`
- [[Reference/Modules/learnloop/intent/inline_checks|learnloop.intent.inline_checks]] — imports `_Sections`; calls `_Sections`
- [[Reference/Modules/learnloop/scheduling/intent/resolution|learnloop.scheduling.intent.resolution]] — imports `load_snapshots`; calls `load_snapshots`
- [[Reference/Modules/learnloop/scheduling/intent/serving|learnloop.scheduling.intent.serving]] — imports `intent_serving`; calls `intent_serving`

### Platform and third-party dependencies

- Standard library: `__future__`, `collections`, `dataclasses`, `hashlib`, `json`, `typing`
- Third party: none imported directly

## Larger workflow participation

Use this module in context through:

- [[Initialize a Vault]]
- [[Start a Learning Cycle]]

Static participation evidence comes from [[Reference/Modules/learnloop/intent/inline_administration|learnloop.intent.inline_administration]], [[Reference/Modules/learnloop_sidecar/check_door|learnloop_sidecar.check_door]].

The workflow notes own end-to-end sequencing; this reference owns only the module-level source map, contracts, and change surface.

## Tests that define behavior

- [tests/test_check_open_door_census.py](../../../../../../tests/test_check_open_door_census.py) — direct import
  - `test_with_no_check_open_or_once_the_answer_is_practice_the_door_does_nothing`

## Modification guidance

- Make changes here when the responsibility remains check view within learnloop.intent; otherwise move the behavior to its owning boundary.
- Run the directly importing tests below, then the architecture/import-linter checks when imports or public ownership change.
- Treat `__all__` as an intentional compatibility surface and update consumers and documentation when it changes.

### Regeneration and review checklist

1. Modify [src/learnloop/intent/check_view.py](../../../../../../src/learnloop/intent/check_view.py) and its owning tests.
2. Regenerate [[Module Catalog]] so imports, symbols, source provenance, and test anchors remain current.
3. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_validate.py`.
4. If ownership or workflow behavior changed, update the linked canonical concept or workflow note—not a duplicate explanation here.
