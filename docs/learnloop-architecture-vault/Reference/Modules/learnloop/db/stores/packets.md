---
title: "learnloop.db.stores.packets"
type: "module-reference"
status: "current"
refactor_status: "ACTIVE"
version: "1.0.0"
source_path: "src/learnloop/db/stores/packets.py"
source_paths:
  - "src/learnloop/db/stores/packets.py"
generated: true
generated_at: "2026-11-02"
package: "learnloop.db.stores"
layer: "infrastructure"
concepts:
  - "State and Persistence"
  - "Architecture Overview"
workflows:
  - "Inspect Persistent State"
  - "Doctor Migrations and Recovery"
aliases:
  - "learnloop.db.stores.packets module"
  - "src/learnloop/db/stores/packets.py"
tags:
  - "docs/module"
  - "architecture/reference"
  - "refactor/active"
  - "layer/infrastructure"
  - "package/learnloop-db-stores"
---

# `learnloop.db.stores.packets`

> [!info] Generated source reference
> Facts in this note are generated from the Python AST and repository tests, at the commit in [[Reference/_generated|Generated Reference Provenance]]. Purpose and change guidance are conservative inferences from those facts. Regenerate with `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_generate.py`; do not hand-edit generated sections.

Up: [[Reference/Modules/learnloop/db/stores/_package|learnloop.db.stores]] · Root: [[Module Catalog]] · Jump to [[#Public API|API]], [[#Who imports or calls it|callers]], [[#Tests that define behavior|tests]], or [[#Modification guidance|change guidance]].

## Why this module exists

`learnloop.db.stores.packets` exists within [[Reference/Modules/learnloop/db/stores/_package|learnloop.db.stores]] to own the behavior summarized by its module contract: What a model was shown: the packet manifest and its read-back (evidence packets §7.3, step EP2; the audit's P1).

The authoritative system-level explanation remains in [[State and Persistence]], [[Architecture Overview]]; this note records where this source module participates rather than restating those concepts.

^module-purpose

## Source facts

| Fact | Value |
|---|---|
| Source | [src/learnloop/db/stores/packets.py](../../../../../../../src/learnloop/db/stores/packets.py) |
| Source lines | 313 |
| Owning package | [[Reference/Modules/learnloop/db/stores/_package|learnloop.db.stores]] |
| Architecture layer | `infrastructure` |
| Refactor status | `ACTIVE` |

## Public API

- `canonical(value: Any) -> str` ([source](../../../../../../../src/learnloop/db/stores/packets.py), line 56)
- `sha256(text: str) -> str` ([source](../../../../../../../src/learnloop/db/stores/packets.py), line 60)
- `payload_hash(content_json: Any, content_text: Any) -> str` ([source](../../../../../../../src/learnloop/db/stores/packets.py), line 64) — A stored router payload's ``content_hash`` (``router.plan_log``): the sha256 of ``{"json", "text"}``.
- `dispatched(payload: Mapping[str, Any]) -> str` ([source](../../../../../../../src/learnloop/db/stores/packets.py), line 70) — The bytes a router payload stands for: its text, else its JSON body, canonical.
- `sections(rows: Mapping[str, Sequence[Any]], *, cut_by_bytes: Mapping[str, int] | None=None, source_limited: Iterable[str]=(), rule: str | None=None) -> tuple[dict[str, Any], dict[str, Any]]` ([source](../../../../../../../src/learnloop/db/stores/packets.py), line 85) — Per section: how many rows were offered, kept and cut by the byte limit (with its rule), and whether a source query stopped at its own limit (rows it never returned: their number is not known, so it is a flag); and each kept row's id and the first 16 hex of its content hash.
- `card_rows(card: Mapping[str, Any]) -> dict[str, list[Any]]` ([source](../../../../../../../src/learnloop/db/stores/packets.py), line 106) — The Decider card's rows by section: every top-level list, and each list under ``evidence_sections``.
- `router_packet(name: str, *, answer: DecisionRecord, router: Mapping[str, Any], cutoff: Mapping[str, Any]) -> DecisionRecord | None` ([source](../../../../../../../src/learnloop/db/stores/packets.py), line 124) — The ``packet`` record of one of the router's two model calls (``decider`` or ``llm``), a child of its ``model_answer``, from what the decision's record already holds: the request and response payloads, and the builder's account of what it kept and cut (the Decider's card and its…
- `policy_card_inputs(state: Mapping[str, Any], *, card: Any) -> dict[str, Any]` ([source](../../../../../../../src/learnloop/db/stores/packets.py), line 178) — What the action model's card builder kept and cut (``daily_plan.objective_card.decision_card``'s frozen state), as the manifest records it: each history section's rows, the byte limit's cuts (``left_out``, oldest first) and the sections whose source query reached its row limit.
- `as_recorded(connection: Any, decision_id: str, *, retention_days: int | None=None, now: datetime | None=None) -> dict[str, Any]` ([source](../../../../../../../src/learnloop/db/stores/packets.py), line 250) — What a recorded decision was shown, with each payload's state (module docstring).

### Module constants

- `KIND` ([src/learnloop/db/stores/packets.py](../../../../../../../src/learnloop/db/stores/packets.py), line 36)
- `MANIFEST_VERSION` ([src/learnloop/db/stores/packets.py](../../../../../../../src/learnloop/db/stores/packets.py), line 37)
- `EXACT` ([src/learnloop/db/stores/packets.py](../../../../../../../src/learnloop/db/stores/packets.py), line 39)
- `PRUNED` ([src/learnloop/db/stores/packets.py](../../../../../../../src/learnloop/db/stores/packets.py), line 40)
- `MISSING` ([src/learnloop/db/stores/packets.py](../../../../../../../src/learnloop/db/stores/packets.py), line 41)
- `NOT_SENT` ([src/learnloop/db/stores/packets.py](../../../../../../../src/learnloop/db/stores/packets.py), line 42)
- `STATES` ([src/learnloop/db/stores/packets.py](../../../../../../../src/learnloop/db/stores/packets.py), line 43)
- `ROUTER_PAYLOADS` ([src/learnloop/db/stores/packets.py](../../../../../../../src/learnloop/db/stores/packets.py), line 46)
- `ROUTER_DECISIONS` ([src/learnloop/db/stores/packets.py](../../../../../../../src/learnloop/db/stores/packets.py), line 47)
- `CAPTURES` ([src/learnloop/db/stores/packets.py](../../../../../../../src/learnloop/db/stores/packets.py), line 48)
- `_ROW_IDS` ([src/learnloop/db/stores/packets.py](../../../../../../../src/learnloop/db/stores/packets.py), line 51)
- `_PRUNED_FACTS` ([src/learnloop/db/stores/packets.py](../../../../../../../src/learnloop/db/stores/packets.py), line 53)

### Explicit exports

`__all__` declares:

- `CAPTURES`
- `EXACT`
- `KIND`
- `MANIFEST_VERSION`
- `MISSING`
- `NOT_SENT`
- `PRUNED`
- `ROUTER_DECISIONS`
- `ROUTER_PAYLOADS`
- `STATES`
- `as_recorded`
- `canonical`
- `card_rows`
- `dispatched`
- `payload_hash`
- `policy_card_inputs`
- `router_packet`
- `sections`
- `sha256`

## Internal implementation anchors

- `_row_id(row: Any) -> str | None` ([source](../../../../../../../src/learnloop/db/stores/packets.py), line 77)
- `_rendering(text: str) -> dict[str, Any]` ([source](../../../../../../../src/learnloop/db/stores/packets.py), line 120)
- `_decode(raw: Any, default: Any) -> Any` ([source](../../../../../../../src/learnloop/db/stores/packets.py), line 196)
- `_records(connection: Any, decision_id: str) -> list[dict[str, Any]]` ([source](../../../../../../../src/learnloop/db/stores/packets.py), line 203) — The packet records of ``decision_id``: a packet record itself, the children of a record (a ``model_answer``), the grandchildren of a ``plan_block``, or every packet hanging from a router decision row.
- `_older_than(created_at: Any, retention_days: int | None, now: datetime | None) -> bool` ([source](../../../../../../../src/learnloop/db/stores/packets.py), line 217)
- `_router_payload(connection: Any, decision: str | None, recorded: Mapping[str, Any] | None, *, sent: bool, pruned: bool) -> dict[str, Any]` ([source](../../../../../../../src/learnloop/db/stores/packets.py), line 229)
- `_captures(connection: Any, decision_id: str) -> list[str]` ([source](../../../../../../../src/learnloop/db/stores/packets.py), line 286) — The diagnosis family's frozen captures of ``decision_id``: the id itself when it is one, else those the decision's text writes speak through (a diagnosis record's ``attempt_diagnoses`` row).

## Who imports or calls it

> [!note] Static evidence boundary
> “Calls” below means a direct call through a statically imported name that the AST can resolve. Registry, entry-point, reflection, and string-based dispatch can add runtime consumers.

- [[Reference/Modules/learnloop/daily_plan/boundary_records|learnloop.daily_plan.boundary_records]] — imports `module`; statically calls `router_packet`, `sha256`
- [[Reference/Modules/learnloop/daily_plan/objective_chooser|learnloop.daily_plan.objective_chooser]] — imports `policy_card_inputs`; statically calls `policy_card_inputs`
- [[Reference/Modules/learnloop/scheduling/router_forecasts|learnloop.scheduling.router_forecasts]] — imports `module`

## Dependencies

### LearnLoop dependencies

- [[Reference/Modules/learnloop/db/stores/input_captures|learnloop.db.stores.input_captures]] — imports `packet_detail`; calls `packet_detail`
- [[Reference/Modules/learnloop/provenance|learnloop.provenance]] — imports `DecisionRecord`, `module`; calls `DecisionRecord`, `ref`

### Platform and third-party dependencies

- Standard library: `__future__`, `collections`, `datetime`, `hashlib`, `json`, `typing`
- Third party: none imported directly

## Larger workflow participation

Use this module in context through:

- [[Inspect Persistent State]]
- [[Doctor Migrations and Recovery]]

Static participation evidence comes from [[Reference/Modules/learnloop/daily_plan/boundary_records|learnloop.daily_plan.boundary_records]], [[Reference/Modules/learnloop/daily_plan/objective_chooser|learnloop.daily_plan.objective_chooser]], [[Reference/Modules/learnloop/scheduling/router_forecasts|learnloop.scheduling.router_forecasts]].

The workflow notes own end-to-end sequencing; this reference owns only the module-level source map, contracts, and change surface.

## Tests that define behavior

- [tests/test_ep2_packet_manifests.py](../../../../../../../tests/test_ep2_packet_manifests.py) — direct import
  - `test_a_diagnosis_input_reads_through_its_capture_with_no_second_record`
  - `test_a_model_never_asked_reads_not_sent`
  - `test_as_recorded_reads_every_payload_exact_and_unchanged_by_later_corrections`
  - `test_each_routed_model_call_records_what_it_was_shown`
  - `test_payloads_gone_read_pruned_after_retention_and_missing_inside_it`

## Modification guidance

- Change persistence mechanics or the owning table-family API here. Schema changes must include a migration, an explicit table role, and rebuild/compatibility review.
- Run the directly importing tests below, then the architecture/import-linter checks when imports or public ownership change.
- Treat `__all__` as an intentional compatibility surface and update consumers and documentation when it changes.

### Regeneration and review checklist

1. Modify [src/learnloop/db/stores/packets.py](../../../../../../../src/learnloop/db/stores/packets.py) and its owning tests.
2. Regenerate [[Module Catalog]] so imports, symbols, source provenance, and test anchors remain current.
3. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_validate.py`.
4. If ownership or workflow behavior changed, update the linked canonical concept or workflow note—not a duplicate explanation here.
