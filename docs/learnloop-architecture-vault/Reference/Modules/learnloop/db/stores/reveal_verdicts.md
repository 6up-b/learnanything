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

`learnloop.db.stores.reveal_verdicts` exists within [[Reference/Modules/learnloop/db/stores/_package|learnloop.db.stores]] to own the behavior summarized by its module contract: The reveal verdicts' store (migration 281): one append-only row per judged display and item.

The authoritative system-level explanation remains in [[State and Persistence]], [[Architecture Overview]]; this note records where this source module participates rather than restating those concepts.

^module-purpose

## Source facts

| Fact | Value |
|---|---|
| Source | [src/learnloop/db/stores/reveal_verdicts.py](../../../../../../../src/learnloop/db/stores/reveal_verdicts.py) |
| Source lines | 149 |
| Owning package | [[Reference/Modules/learnloop/db/stores/_package|learnloop.db.stores]] |
| Architecture layer | `infrastructure` |
| Refactor status | `ACTIVE` |

## Public API

- `insert_verdict(connection: Any, record: Mapping[str, Any]) -> str` ([source](../../../../../../../src/learnloop/db/stores/reveal_verdicts.py), line 31) — Append one verdict (``record`` holds :data:`COLUMNS`, ``criteria`` and ``judgment_ids`` as lists); its id.
- `verdict_for_display(connection: Any, *, display_kind: str, display_id: str, practice_item_id: str) -> dict[str, Any] | None` ([source](../../../../../../../src/learnloop/db/stores/reveal_verdicts.py), line 49) — The stored verdict on one display and item (any status), or None while it is unjudged.
- `stream_rows_for_target(connection: Any, *, practice_item_id: str | None, learning_object_id: str | None) -> list[dict[str, Any]]` ([source](../../../../../../../src/learnloop/db/stores/reveal_verdicts.py), line 59) — The ``ok`` verdicts on the item OR anywhere in its learning object, as rows of the ledger's stream (``serve_eligibility.verdict_stream_row``), oldest first.
- `gave_away_by_verdict(repository: Any, *, display_id: str, practice_item_id: str, known_by: str | None) -> bool | None` ([source](../../../../../../../src/learnloop/db/stores/reveal_verdicts.py), line 85) — Whether the display's ``ok`` verdict, known by ``known_by`` (None: now), says it gave the answer away; None when it has none by then (pending, or the Decider gave no answer).
- `verdicts_between(connection: Any, *, practice_item_id: str, since: str | None, until: str) -> list[dict[str, Any]]` ([source](../../../../../../../src/learnloop/db/stores/reveal_verdicts.py), line 106) — Every verdict (any status) on displays of the item shown in ``(since, until]``, oldest first.
- `all_verdicts(connection: Any) -> list[dict[str, Any]]` ([source](../../../../../../../src/learnloop/db/stores/reveal_verdicts.py), line 116)
- `decoded_criteria(row: Mapping[str, Any]) -> list[dict[str, Any]]` ([source](../../../../../../../src/learnloop/db/stores/reveal_verdicts.py), line 120)
- `judged_displays(connection: Any, display_ids: Sequence[str]) -> set[str]` ([source](../../../../../../../src/learnloop/db/stores/reveal_verdicts.py), line 128) — Which of ``display_ids`` already hold a verdict of any status.

### Module constants

- `TABLE` ([src/learnloop/db/stores/reveal_verdicts.py](../../../../../../../src/learnloop/db/stores/reveal_verdicts.py), line 18)
- `COLUMNS` ([src/learnloop/db/stores/reveal_verdicts.py](../../../../../../../src/learnloop/db/stores/reveal_verdicts.py), line 19)

### Explicit exports

`__all__` declares:

- `COLUMNS`
- `TABLE`
- `all_verdicts`
- `decoded_criteria`
- `gave_away_by_verdict`
- `insert_verdict`
- `judged_displays`
- `stream_rows_for_target`
- `verdict_for_display`
- `verdicts_between`

## Internal implementation anchors

- `_rows(cursor: Any) -> list[dict[str, Any]]` ([source](../../../../../../../src/learnloop/db/stores/reveal_verdicts.py), line 26)

## Who imports or calls it

> [!note] Static evidence boundary
> “Calls” below means a direct call through a statically imported name that the AST can resolve. Registry, entry-point, reflection, and string-based dispatch can add runtime consumers.

- [[Reference/Modules/learnloop/attempts/coldness_receipt|learnloop.attempts.coldness_receipt]] — imports `gave_away_by_verdict`; statically calls `gave_away_by_verdict`
- [[Reference/Modules/learnloop/attempts/reveal_verdict_job|learnloop.attempts.reveal_verdict_job]] — imports `module`; statically calls `decoded_criteria`, `insert_verdict`, `verdict_for_display`, `verdicts_between`
- [[Reference/Modules/learnloop/db/stores/questions|learnloop.db.stores.questions]] — imports `stream_rows_for_target`; statically calls `stream_rows_for_target`

## Dependencies

### LearnLoop dependencies

- [[Reference/Modules/learnloop/ids|learnloop.ids]] — imports `new_ulid`; calls `new_ulid`
- [[Reference/Modules/learnloop/serve_eligibility|learnloop.serve_eligibility]] — imports `VERDICT_OK`, `verdict_stream_row`; calls `verdict_stream_row`

### Platform and third-party dependencies

- Standard library: `__future__`, `collections`, `json`, `sqlite3`, `typing`
- Third party: none imported directly

## Larger workflow participation

Use this module in context through:

- [[Process Model Output]]
- [[Inspect Persistent State]]

Static participation evidence comes from [[Reference/Modules/learnloop/attempts/coldness_receipt|learnloop.attempts.coldness_receipt]], [[Reference/Modules/learnloop/attempts/reveal_verdict_job|learnloop.attempts.reveal_verdict_job]], [[Reference/Modules/learnloop/db/stores/questions|learnloop.db.stores.questions]].

The workflow notes own end-to-end sequencing; this reference owns only the module-level source map, contracts, and change surface.

## Tests that define behavior

No test imports this module directly. These tests exercise a direct production consumer:

- [tests/test_attempt_predicate_characterization.py](../../../../../../../tests/test_attempt_predicate_characterization.py) — imports consumer [[Reference/Modules/learnloop/attempts/coldness_receipt|learnloop.attempts.coldness_receipt]]
- [tests/test_certification_cold_probe.py](../../../../../../../tests/test_certification_cold_probe.py) — imports consumer [[Reference/Modules/learnloop/attempts/coldness_receipt|learnloop.attempts.coldness_receipt]]
- [tests/test_cold_retry_reschedule.py](../../../../../../../tests/test_cold_retry_reschedule.py) — imports consumer [[Reference/Modules/learnloop/attempts/coldness_receipt|learnloop.attempts.coldness_receipt]]
- [tests/test_coldness_receipt.py](../../../../../../../tests/test_coldness_receipt.py) — imports consumer [[Reference/Modules/learnloop/attempts/coldness_receipt|learnloop.attempts.coldness_receipt]]
- [tests/test_held_grade_evidence.py](../../../../../../../tests/test_held_grade_evidence.py) — imports consumer [[Reference/Modules/learnloop/attempts/coldness_receipt|learnloop.attempts.coldness_receipt]]
- [tests/test_own_disclosure_tag.py](../../../../../../../tests/test_own_disclosure_tag.py) — imports consumer [[Reference/Modules/learnloop/attempts/coldness_receipt|learnloop.attempts.coldness_receipt]]
- [tests/test_reader_ca5a_find_section.py](../../../../../../../tests/test_reader_ca5a_find_section.py) — imports consumer [[Reference/Modules/learnloop/attempts/coldness_receipt|learnloop.attempts.coldness_receipt]]
- [tests/test_reveal_read_identity.py](../../../../../../../tests/test_reveal_read_identity.py) — imports consumer [[Reference/Modules/learnloop/attempts/coldness_receipt|learnloop.attempts.coldness_receipt]]
- [tests/test_reveal_verdicts.py](../../../../../../../tests/test_reveal_verdicts.py) — imports consumer [[Reference/Modules/learnloop/attempts/coldness_receipt|learnloop.attempts.coldness_receipt]]
- [tests/test_sidecar_remediation_surfaces.py](../../../../../../../tests/test_sidecar_remediation_surfaces.py) — imports consumer [[Reference/Modules/learnloop/attempts/coldness_receipt|learnloop.attempts.coldness_receipt]]
- [tests/reveal_verdict_fakes.py](../../../../../../../tests/reveal_verdict_fakes.py) — imports consumer [[Reference/Modules/learnloop/attempts/reveal_verdict_job|learnloop.attempts.reveal_verdict_job]]

## Modification guidance

- Change persistence mechanics or the owning table-family API here. Schema changes must include a migration, an explicit table role, and rebuild/compatibility review.
- Run the directly importing tests below, then the architecture/import-linter checks when imports or public ownership change.
- Treat `__all__` as an intentional compatibility surface and update consumers and documentation when it changes.

### Regeneration and review checklist

1. Modify [src/learnloop/db/stores/reveal_verdicts.py](../../../../../../../src/learnloop/db/stores/reveal_verdicts.py) and its owning tests.
2. Regenerate [[Module Catalog]] so imports, symbols, source provenance, and test anchors remain current.
3. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_validate.py`.
4. If ownership or workflow behavior changed, update the linked canonical concept or workflow note—not a duplicate explanation here.
