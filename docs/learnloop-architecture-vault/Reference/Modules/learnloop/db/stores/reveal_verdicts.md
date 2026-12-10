---
title: "learnloop.db.stores.reveal_verdicts"
type: "module-reference"
status: "current"
refactor_status: "ACTIVE"
version: "1.0.0"
source_path: "src/learnloop/db/stores/reveal_verdicts.py"
source_paths:
  - "src/learnloop/db/stores/reveal_verdicts.py"
generated: true
generated_at: "2026-11-02"
package: "learnloop.db.stores"
layer: "infrastructure"
concepts:
  - "State and Persistence"
  - "Architecture Overview"
workflows:
  - "Process Model Output"
  - "Inspect Persistent State"
aliases:
  - "learnloop.db.stores.reveal_verdicts module"
  - "src/learnloop/db/stores/reveal_verdicts.py"
tags:
  - "docs/module"
  - "architecture/reference"
  - "refactor/active"
  - "layer/infrastructure"
  - "package/learnloop-db-stores"
---

# `learnloop.db.stores.reveal_verdicts`

> [!info] Generated source reference
> Facts in this note are generated from the Python AST and repository tests, at the commit in [[Reference/_generated|Generated Reference Provenance]]. Purpose and change guidance are conservative inferences from those facts. Regenerate with `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_generate.py`; do not hand-edit generated sections.

Up: [[Reference/Modules/learnloop/db/stores/_package|learnloop.db.stores]] · Root: [[Module Catalog]] · Jump to [[#Public API|API]], [[#Who imports or calls it|callers]], [[#Tests that define behavior|tests]], or [[#Modification guidance|change guidance]].

## Why this module exists

`learnloop.db.stores.reveal_verdicts` exists within [[Reference/Modules/learnloop/db/stores/_package|learnloop.db.stores]] to own the behavior summarized by its module contract: The reveal verdicts' store (migration 281): the verdicts, the judgment inputs recorded at display time, and what each decision knew of the verdicts (its watermark).

The authoritative system-level explanation remains in [[State and Persistence]], [[Architecture Overview]]; this note records where this source module participates rather than restating those concepts.

^module-purpose

## Source facts

| Fact | Value |
|---|---|
| Source | [src/learnloop/db/stores/reveal_verdicts.py](../../../../../../../src/learnloop/db/stores/reveal_verdicts.py) |
| Source lines | 302 |
| Owning package | [[Reference/Modules/learnloop/db/stores/_package|learnloop.db.stores]] |
| Architecture layer | `infrastructure` |
| Refactor status | `ACTIVE` |

## Public API

- `reads_verdicts(tags: Iterable[str | None]) -> bool` ([source](../../../../../../../src/learnloop/db/stores/reveal_verdicts.py), line 49) — Whether work under these algorithm tags reads reveal verdicts (any at or above the reveal adjudication's tag).
- `knowledge_for(version: str | None) -> Knowledge` ([source](../../../../../../../src/learnloop/db/stores/reveal_verdicts.py), line 55) — A live read's knowledge for a vault at ``version``: every verdict at or above the tag, none below it.
- `vault_knowledge(sqlite_path: Path | str) -> Knowledge` ([source](../../../../../../../src/learnloop/db/stores/reveal_verdicts.py), line 61) — A live read's knowledge for the vault whose database is ``sqlite_path``, by the tag the work in this context runs under (the writer fence's binding: the request's vault, the repository's, else the config this process loaded); none when no vault was loaded for it.
- `connection_knowledge(connection: Any) -> Knowledge` ([source](../../../../../../../src/learnloop/db/stores/reveal_verdicts.py), line 71) — :func:`vault_knowledge` for the database a connection is open on (none for a connection without one).
- `attempt_knowledge(connection: Any, attempt_id: str | None, *, reads: bool) -> Knowledge` ([source](../../../../../../../src/learnloop/db/stores/reveal_verdicts.py), line 83) — A read as of an attempt: the verdicts it recorded knowing (``reveal_watermarks``; none recorded, none known); none below the tag (``reads`` false), where the table is not read.
- `insert_verdict(connection: Any, record: Mapping[str, Any]) -> str` ([source](../../../../../../../src/learnloop/db/stores/reveal_verdicts.py), line 95) — Append one verdict (``record`` holds :data:`COLUMNS`, ``criteria`` and ``judgment_ids`` as lists); its id.
- `verdict_for_display(connection: Any, *, display_kind: str, display_id: str, practice_item_id: str) -> dict[str, Any] | None` ([source](../../../../../../../src/learnloop/db/stores/reveal_verdicts.py), line 117) — The stored verdict on one display and item (any status), or None while it is unjudged.
- `current_watermark(connection: Any) -> int` ([source](../../../../../../../src/learnloop/db/stores/reveal_verdicts.py), line 127) — The largest verdict sequence stored now (0 for none): what a decision taken now knows.
- `stream_rows_for_target(connection: Any, *, practice_item_id: str | None, learning_object_id: str | None, watermark: int | None=None) -> list[dict[str, Any]]` ([source](../../../../../../../src/learnloop/db/stores/reveal_verdicts.py), line 139) — The ``ok`` verdicts on the item OR anywhere in its learning object, at or below ``watermark`` (None: every one), as rows of the ledger's stream (``serve_eligibility.verdict_stream_row``), oldest first.
- `gave_away_by_verdict(repository: Any, *, display_id: str, practice_item_id: str, knowledge: Knowledge) -> bool | None` ([source](../../../../../../../src/learnloop/db/stores/reveal_verdicts.py), line 165) — Whether the display's ``ok`` verdict that ``knowledge`` admits says it gave the answer away; None when it has none the read may know (pending, the Decider gave no answer, below the tag) or its shown text stated the key exactly (the count decides that display, whatever the verdic…
- `verdicts_between(connection: Any, *, practice_item_id: str, since: str | None, until: str) -> list[dict[str, Any]]` ([source](../../../../../../../src/learnloop/db/stores/reveal_verdicts.py), line 183) — Every verdict (any status) on displays of the item shown in ``(since, until]``, in sequence order.
- `all_verdicts(connection: Any) -> list[dict[str, Any]]` ([source](../../../../../../../src/learnloop/db/stores/reveal_verdicts.py), line 193)
- `decoded_criteria(row: Mapping[str, Any]) -> list[dict[str, Any]]` ([source](../../../../../../../src/learnloop/db/stores/reveal_verdicts.py), line 197)
- `record_watermark(connection: Any, *, owner_kind: str, owner_id: str, watermark: int, verdict_ids: Sequence[str], primed_by: str | None, recorded_at: str) -> None` ([source](../../../../../../../src/learnloop/db/stores/reveal_verdicts.py), line 208) — Record, in the decision's own transaction, the largest verdict sequence it saw and the verdicts it applied.
- `watermark_of(connection: Any, owner_kind: str, owner_id: str) -> int | None` ([source](../../../../../../../src/learnloop/db/stores/reveal_verdicts.py), line 218) — The watermark a decision recorded, or None (it recorded none: before the tag).
- `watermarks(connection: Any, owner_kind: str='attempt') -> dict[str, int]` ([source](../../../../../../../src/learnloop/db/stores/reveal_verdicts.py), line 232) — Every recorded watermark of ``owner_kind``, by owner (empty before migration 281).
- `input_digest(payload: Mapping[str, Any]) -> str` ([source](../../../../../../../src/learnloop/db/stores/reveal_verdicts.py), line 248)
- `record_input(connection: Any, *, display_kind: str, display_id: str, practice_item_id: str, contract_version_id: str | None, payload: Mapping[str, Any], recorded_at: str) -> str` ([source](../../../../../../../src/learnloop/db/stores/reveal_verdicts.py), line 252) — Record a display's judgment input once (a second record of the same display is refused by its guard).
- `input_for(connection: Any, *, display_kind: str, display_id: str, practice_item_id: str) -> dict[str, Any] | None` ([source](../../../../../../../src/learnloop/db/stores/reveal_verdicts.py), line 265) — A display's recorded judgment input (``input`` decoded, ``contract_version_id``, ``input_hash``), or None.

### Module constants

- `TABLE` ([src/learnloop/db/stores/reveal_verdicts.py](../../../../../../../src/learnloop/db/stores/reveal_verdicts.py), line 25)
- `INPUTS` ([src/learnloop/db/stores/reveal_verdicts.py](../../../../../../../src/learnloop/db/stores/reveal_verdicts.py), line 26)
- `WATERMARKS` ([src/learnloop/db/stores/reveal_verdicts.py](../../../../../../../src/learnloop/db/stores/reveal_verdicts.py), line 27)
- `COLUMNS` ([src/learnloop/db/stores/reveal_verdicts.py](../../../../../../../src/learnloop/db/stores/reveal_verdicts.py), line 28)

### Explicit exports

`__all__` declares:

- `COLUMNS`
- `INPUTS`
- `TABLE`
- `WATERMARKS`
- `all_verdicts`
- `attempt_knowledge`
- `connection_knowledge`
- `current_watermark`
- `decoded_criteria`
- `gave_away_by_verdict`
- `input_digest`
- `input_for`
- `insert_verdict`
- `knowledge_for`
- `reads_verdicts`
- `record_input`
- `record_watermark`
- `stream_rows_for_target`
- `vault_knowledge`
- `verdict_for_display`
- `verdicts_between`
- `watermark_of`
- `watermarks`

## Internal implementation anchors

- `_rows(cursor: Any) -> list[dict[str, Any]]` ([source](../../../../../../../src/learnloop/db/stores/reveal_verdicts.py), line 35)
- `_absent(exc: sqlite3.OperationalError) -> bool` ([source](../../../../../../../src/learnloop/db/stores/reveal_verdicts.py), line 40) — A database older than migration 281 (a read-only copy opened unmigrated) holds none of these tables.

## Who imports or calls it

> [!note] Static evidence boundary
> “Calls” below means a direct call through a statically imported name that the AST can resolve. Registry, entry-point, reflection, and string-based dispatch can add runtime consumers.

- [[Reference/Modules/learnloop/adaptive_difficulty/serve_inputs|learnloop.adaptive_difficulty.serve_inputs]] — imports `knowledge_for`; statically calls `knowledge_for`
- [[Reference/Modules/learnloop/attempts/coldness_receipt|learnloop.attempts.coldness_receipt]] — imports `gave_away_by_verdict`; statically calls `gave_away_by_verdict`
- [[Reference/Modules/learnloop/attempts/reveal_decisions|learnloop.attempts.reveal_decisions]] — imports `current_watermark`, `record_watermark`; statically calls `current_watermark`, `record_watermark`
- [[Reference/Modules/learnloop/attempts/reveal_verdict_job|learnloop.attempts.reveal_verdict_job]] — imports `module`; statically calls `decoded_criteria`, `input_for`, `insert_verdict`, `verdict_for_display`, `verdicts_between`, `watermark_of`
- [[Reference/Modules/learnloop/daily_plan/objective_inputs|learnloop.daily_plan.objective_inputs]] — imports `connection_knowledge`; statically calls `connection_knowledge`
- [[Reference/Modules/learnloop/db/stores/practice_index|learnloop.db.stores.practice_index]] — imports `connection_knowledge`; statically calls `connection_knowledge`
- [[Reference/Modules/learnloop/db/stores/questions|learnloop.db.stores.questions]] — imports `attempt_knowledge`, `connection_knowledge`, `reads_verdicts`, `stream_rows_for_target`; statically calls `attempt_knowledge`, `connection_knowledge`, `reads_verdicts`, `stream_rows_for_target`
- [[Reference/Modules/learnloop/db/stores/source_service|learnloop.db.stores.source_service]] — imports `connection_knowledge`; statically calls `connection_knowledge`
- [[Reference/Modules/learnloop/delayed_checks|learnloop.delayed_checks]] — imports `connection_knowledge`; statically calls `connection_knowledge`
- [[Reference/Modules/learnloop/diagnosis/text_gaps/provenance|learnloop.diagnosis.text_gaps.provenance]] — imports `connection_knowledge`; statically calls `connection_knowledge`
- [[Reference/Modules/learnloop/field/signals|learnloop.field.signals]] — imports `knowledge_for`, `watermarks`; statically calls `knowledge_for`, `watermarks`
- [[Reference/Modules/learnloop/instructional/exposure|learnloop.instructional.exposure]] — imports `connection_knowledge`; statically calls `connection_knowledge`
- [[Reference/Modules/learnloop/instructional/reader_followups|learnloop.instructional.reader_followups]] — imports `connection_knowledge`; statically calls `connection_knowledge`
- [[Reference/Modules/learnloop/learner/lesson_weight|learnloop.learner.lesson_weight]] — imports `connection_knowledge`; statically calls `connection_knowledge`
- [[Reference/Modules/learnloop/learner_context|learnloop.learner_context]] — imports `attempt_knowledge`, `connection_knowledge`; statically calls `attempt_knowledge`, `connection_knowledge`
- [[Reference/Modules/learnloop/practice_index/retrieval|learnloop.practice_index.retrieval]] — imports `connection_knowledge`; statically calls `connection_knowledge`
- [[Reference/Modules/learnloop/source_retrieval/deliverable_path|learnloop.source_retrieval.deliverable_path]] — imports `connection_knowledge`; statically calls `connection_knowledge`
- [[Reference/Modules/learnloop/substrate/intervention_outcomes|learnloop.substrate.intervention_outcomes]] — imports `connection_knowledge`, `knowledge_for`, `watermarks`; statically calls `connection_knowledge`, `knowledge_for`, `watermarks`
- [[Reference/Modules/learnloop/tutor/reveal_inputs|learnloop.tutor.reveal_inputs]] — imports `record_input`; statically calls `record_input`

## Dependencies

### LearnLoop dependencies

- [[Reference/Modules/learnloop/algorithm_versions|learnloop.algorithm_versions]] — imports `REVEAL_VERDICT_VERSIONS`
- [[Reference/Modules/learnloop/db/evidence_order|learnloop.db.evidence_order]] — imports `module`; calls `hide`
- [[Reference/Modules/learnloop/db/writer_fence|learnloop.db.writer_fence]] — imports `module`; calls `binding`
- [[Reference/Modules/learnloop/ids|learnloop.ids]] — imports `new_ulid`; calls `new_ulid`
- [[Reference/Modules/learnloop/serve_eligibility|learnloop.serve_eligibility]] — imports `Knowledge`, `LIVE`, `NO_VERDICTS`, `VERDICT_OK`, `through`, `verdict_stream_row`; calls `through`, `verdict_stream_row`

### Platform and third-party dependencies

- Standard library: `__future__`, `collections`, `hashlib`, `json`, `pathlib`, `sqlite3`, `typing`
- Third party: none imported directly

## Larger workflow participation

Use this module in context through:

- [[Process Model Output]]
- [[Inspect Persistent State]]

Static participation evidence comes from [[Reference/Modules/learnloop/adaptive_difficulty/serve_inputs|learnloop.adaptive_difficulty.serve_inputs]], [[Reference/Modules/learnloop/attempts/coldness_receipt|learnloop.attempts.coldness_receipt]], [[Reference/Modules/learnloop/attempts/reveal_decisions|learnloop.attempts.reveal_decisions]], [[Reference/Modules/learnloop/attempts/reveal_verdict_job|learnloop.attempts.reveal_verdict_job]], [[Reference/Modules/learnloop/daily_plan/objective_inputs|learnloop.daily_plan.objective_inputs]] and 14 more.

The workflow notes own end-to-end sequencing; this reference owns only the module-level source map, contracts, and change surface.

## Tests that define behavior

- [tests/reveal_feedback_helpers.py](../../../../../../../tests/reveal_feedback_helpers.py) — direct import
- [tests/test_lesson_steps_ls6b_order.py](../../../../../../../tests/test_lesson_steps_ls6b_order.py) — direct import
- [tests/test_reveal_feedback.py](../../../../../../../tests/test_reveal_feedback.py) — direct import
- [tests/test_reveal_feedback_review.py](../../../../../../../tests/test_reveal_feedback_review.py) — direct import
  - `test_a_lexical_only_priming_with_no_judgment_input_serializes_as_stage_1a`
- [tests/test_reveal_verdict_knowledge.py](../../../../../../../tests/test_reveal_verdict_knowledge.py) — direct import
  - `test_below_the_tag_an_unmigrated_read_only_database_reads_as_before`
  - `test_below_the_tag_no_reader_reads_verdicts_on_a_migrated_copy`
  - `test_the_job_and_the_sweep_judge_the_same_recorded_input`
  - `test_the_lesson_weight_read_applies_what_each_attempt_knew`

## Modification guidance

- Change persistence mechanics or the owning table-family API here. Schema changes must include a migration, an explicit table role, and rebuild/compatibility review.
- Run the directly importing tests below, then the architecture/import-linter checks when imports or public ownership change.
- Treat `__all__` as an intentional compatibility surface and update consumers and documentation when it changes.

### Regeneration and review checklist

1. Modify [src/learnloop/db/stores/reveal_verdicts.py](../../../../../../../src/learnloop/db/stores/reveal_verdicts.py) and its owning tests.
2. Regenerate [[Module Catalog]] so imports, symbols, source provenance, and test anchors remain current.
3. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_validate.py`.
4. If ownership or workflow behavior changed, update the linked canonical concept or workflow note—not a duplicate explanation here.
