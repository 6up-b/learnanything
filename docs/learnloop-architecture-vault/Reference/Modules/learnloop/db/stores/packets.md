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
| Source lines | 585 |
| Owning package | [[Reference/Modules/learnloop/db/stores/_package|learnloop.db.stores]] |
| Architecture layer | `infrastructure` |
| Refactor status | `ACTIVE` |

## Public API

- `canonical(value: Any) -> str` ([source](../../../../../../../src/learnloop/db/stores/packets.py), line 88)
- `sha256(text: str) -> str` ([source](../../../../../../../src/learnloop/db/stores/packets.py), line 92)
- `payload_hash(content_json: Any, content_text: Any) -> str` ([source](../../../../../../../src/learnloop/db/stores/packets.py), line 96) — A stored router payload's ``content_hash`` (``router.plan_log``; the card's hash in ``router.card`` is the same function): the sha256 of ``{"json", "text"}``.
- `prepared_text(payload: Mapping[str, Any]) -> str` ([source](../../../../../../../src/learnloop/db/stores/packets.py), line 103) — The bytes a router payload stands for: its text, else its JSON body, canonical.
- `card_sections(card: Mapping[str, Any]) -> dict[str, list[tuple[str | None, Any]]]` ([source](../../../../../../../src/learnloop/db/stores/packets.py), line 134) — The Decider card's rows by section, each as ``(key, row)``: every top-level list (no key: the row names itself); the learning objects, keyed by their topic id (their rows carry none); each list under ``evidence_sections`` and each list one level inside a section that is a mappin…
- `card_inventory(offered: Mapping[str, int], kept: Mapping[str, Any], *, events: Mapping[str, Any]) -> dict[str, Any]` ([source](../../../../../../../src/learnloop/db/stores/packets.py), line 159) — The Decider card builder's account (``router.card.build_card``): per section the rows offered to the builder (``offered``: :func:`card_sections` counts of its inputs before trimming), kept (``kept``: the card), removed (their difference) and whether the section was removed whole…
- `text_blocks(text: str) -> dict[str, int]` ([source](../../../../../../../src/learnloop/db/stores/packets.py), line 181) — The prepared state's text blocks: each ``# heading``'s non-empty lines, in order (a repeated heading is numbered).
- `policy_card_inputs(state: Mapping[str, Any], *, card: Any) -> dict[str, Any]` ([source](../../../../../../../src/learnloop/db/stores/packets.py), line 222) — The action model's card on the objective block path (``daily_plan.objective_card.decision_card``'s frozen state): each history section's rows, the byte limit's cuts (``left_out``, oldest first within a section) and the sections whose source query reached its row limit.
- `call_inputs(name: str, result: Any, *, card: Mapping[str, Any] | None, llm_card: Mapping[str, Any] | None=None, extra: Mapping[str, Any] | None=None) -> dict[str, Any]` ([source](../../../../../../../src/learnloop/db/stores/packets.py), line 243) — What one routed model call's packet records, computed after the decision took its answers and before the block's write: its operations, its inventory and its payloads' hashes.
- `operations(result: Any) -> dict[str, Any]` ([source](../../../../../../../src/learnloop/db/stores/packets.py), line 297) — What the router layer knows of a call, from its own operations (``ComponentResult.operations``): never what a provider sent.
- `packet_id(parent_id: str, call: str | None=None) -> str` ([source](../../../../../../../src/learnloop/db/stores/packets.py), line 328) — A packet's id, derived from its parent record's: ``<answer id>:packet`` under a model answer (one call each), ``<gate id>:packet:<call>`` under a record that holds both calls.
- `router_packet(parent: DecisionRecord, router: Mapping[str, Any], *, cutoff: Mapping[str, Any], call: str | None=None) -> DecisionRecord | None` ([source](../../../../../../../src/learnloop/db/stores/packets.py), line 335) — The ``packet`` record of one routed model call under its written parent (``parent.id`` set), from the call's inputs the decision's record carries (``packet_inputs``, :func:`call_inputs`).
- `router_cutoff() -> dict[str, Any]` ([source](../../../../../../../src/learnloop/db/stores/packets.py), line 370) — The cutoff the router's two models read under: the learner's evidence as it stands at the decision (spec §5.2, ``Cutoff.current()`` at the decision's commit version), named by its preset and its serialization's hash (the same for every decision, so computed once).
- `write_with_packets(connection: Any, records: Iterable[DecisionRecord], router: Mapping[str, Any] | None) -> None` ([source](../../../../../../../src/learnloop/db/stores/packets.py), line 398) — Write ``records`` in order (each with the id it was given or the next of the stream, as before) and, after each routed model answer, its packet, built from the answer as stored (its trace and time).
- `write_under(connection: Any, parent: DecisionRecord, parent_id: str | None, router: Mapping[str, Any] | None) -> None` ([source](../../../../../../../src/learnloop/db/stores/packets.py), line 416) — Each routed call's packet under a written record that holds the decision's calls together (a workflow follow-up's ``followup_gate``, which writes no model answers), after it, built from the record as stored (its trace and time); logged and dropped on failure.
- `as_recorded(connection: Any, decision_id: str, *, retention_days: int | None=None, now: datetime | None=None) -> dict[str, Any]` ([source](../../../../../../../src/learnloop/db/stores/packets.py), line 520) — What a recorded decision was shown, with each payload's state (module docstring).

### Module constants

- `KIND` ([src/learnloop/db/stores/packets.py](../../../../../../../src/learnloop/db/stores/packets.py), line 55)
- `MANIFEST_VERSION` ([src/learnloop/db/stores/packets.py](../../../../../../../src/learnloop/db/stores/packets.py), line 56)
- `STORED` ([src/learnloop/db/stores/packets.py](../../../../../../../src/learnloop/db/stores/packets.py), line 59)
- `PREPARED` ([src/learnloop/db/stores/packets.py](../../../../../../../src/learnloop/db/stores/packets.py), line 60)
- `PRUNED` ([src/learnloop/db/stores/packets.py](../../../../../../../src/learnloop/db/stores/packets.py), line 61)
- `MISSING` ([src/learnloop/db/stores/packets.py](../../../../../../../src/learnloop/db/stores/packets.py), line 62)
- `NOT_SENT` ([src/learnloop/db/stores/packets.py](../../../../../../../src/learnloop/db/stores/packets.py), line 63)
- `UNKNOWN` ([src/learnloop/db/stores/packets.py](../../../../../../../src/learnloop/db/stores/packets.py), line 64)
- `NO_ANSWER` ([src/learnloop/db/stores/packets.py](../../../../../../../src/learnloop/db/stores/packets.py), line 65)
- `STATES` ([src/learnloop/db/stores/packets.py](../../../../../../../src/learnloop/db/stores/packets.py), line 66)
- `NOT_ATTEMPTED` ([src/learnloop/db/stores/packets.py](../../../../../../../src/learnloop/db/stores/packets.py), line 69)
- `ATTEMPTED` ([src/learnloop/db/stores/packets.py](../../../../../../../src/learnloop/db/stores/packets.py), line 70)
- `OPERATION_STATES` ([src/learnloop/db/stores/packets.py](../../../../../../../src/learnloop/db/stores/packets.py), line 71)
- `CAVEAT` ([src/learnloop/db/stores/packets.py](../../../../../../../src/learnloop/db/stores/packets.py), line 73)
- `NOT_OBSERVED` ([src/learnloop/db/stores/packets.py](../../../../../../../src/learnloop/db/stores/packets.py), line 74)
- `ROUTER_PAYLOADS` ([src/learnloop/db/stores/packets.py](../../../../../../../src/learnloop/db/stores/packets.py), line 76)
- `ROUTER_DECISIONS` ([src/learnloop/db/stores/packets.py](../../../../../../../src/learnloop/db/stores/packets.py), line 77)
- `CAPTURES` ([src/learnloop/db/stores/packets.py](../../../../../../../src/learnloop/db/stores/packets.py), line 78)
- `_ROW_IDS` ([src/learnloop/db/stores/packets.py](../../../../../../../src/learnloop/db/stores/packets.py), line 81)
- `_PRUNED_FACTS` ([src/learnloop/db/stores/packets.py](../../../../../../../src/learnloop/db/stores/packets.py), line 83)
- `_KEYED_LISTS` ([src/learnloop/db/stores/packets.py](../../../../../../../src/learnloop/db/stores/packets.py), line 85)

### Explicit exports

`__all__` declares:

- `ATTEMPTED`
- `CAPTURES`
- `CAVEAT`
- `KIND`
- `MANIFEST_VERSION`
- `MISSING`
- `NOT_ATTEMPTED`
- `NOT_OBSERVED`
- `NOT_SENT`
- `NO_ANSWER`
- `OPERATION_STATES`
- `PREPARED`
- `PRUNED`
- `ROUTER_DECISIONS`
- `ROUTER_PAYLOADS`
- `STATES`
- `STORED`
- `UNKNOWN`
- `as_recorded`
- `call_inputs`
- `canonical`
- `card_inventory`
- `card_sections`
- `operations`
- `packet_id`
- `payload_hash`
- `policy_card_inputs`
- `prepared_text`
- `router_cutoff`
- `router_packet`
- `sha256`
- `text_blocks`
- `write_under`
- `write_with_packets`

## Internal implementation anchors

- `_digest(text: str) -> dict[str, Any]` ([source](../../../../../../../src/learnloop/db/stores/packets.py), line 110)
- `_row_id(row: Any) -> str | None` ([source](../../../../../../../src/learnloop/db/stores/packets.py), line 114)
- `_kept_rows(rows: Sequence[tuple[str | None, Any]]) -> list[dict[str, Any]]` ([source](../../../../../../../src/learnloop/db/stores/packets.py), line 122)
- `_name(path: str) -> str` ([source](../../../../../../../src/learnloop/db/stores/packets.py), line 127)
- `_state_of(payload: Mapping[str, Any] | None) -> str | None` ([source](../../../../../../../src/learnloop/db/stores/packets.py), line 198) — The state text a request carried: the prompt itself, or the longest string in a JSON body (the Decider's body carries the state among its fields).
- `_router_cutoff() -> tuple[tuple[str, str], ...]` ([source](../../../../../../../src/learnloop/db/stores/packets.py), line 363)
- `_write_packet(connection: Any, parent: DecisionRecord, router: Mapping[str, Any], call: str | None) -> None` ([source](../../../../../../../src/learnloop/db/stores/packets.py), line 378)
- `_as_stored(connection: Any, record: DecisionRecord, record_id: str) -> DecisionRecord | None` ([source](../../../../../../../src/learnloop/db/stores/packets.py), line 388) — ``record`` as ``provenance.write`` stored it: its id, and the trace and time the write completed it with.
- `_decode(raw: Any, default: Any) -> Any` ([source](../../../../../../../src/learnloop/db/stores/packets.py), line 439)
- `_records(connection: Any, decision_id: str) -> list[dict[str, Any]]` ([source](../../../../../../../src/learnloop/db/stores/packets.py), line 446) — The packet records of ``decision_id``: a packet record itself, the children of a record (a ``model_answer`` or a gate record), the grandchildren of a ``plan_block`` or ``plan_interrupt``, or every packet hanging from a router decision row.
- `_older_than(created_at: Any, retention_days: int | None, now: datetime | None) -> bool` ([source](../../../../../../../src/learnloop/db/stores/packets.py), line 461)
- `_stored(connection: Any, decision: str | None, kind: str) -> tuple[Any, ...] | None` ([source](../../../../../../../src/learnloop/db/stores/packets.py), line 473)
- `_bytes_state(connection: Any, decision: str | None, recorded: Mapping[str, Any], *, old: bool, present: str) -> dict[str, Any]` ([source](../../../../../../../src/learnloop/db/stores/packets.py), line 481) — Whether the bytes a manifest names are still stored and are the ones it hashed (``present`` when they are).
- `_request_state(connection: Any, decision: str | None, core: Mapping[str, Any], *, old: bool) -> dict[str, Any]` ([source](../../../../../../../src/learnloop/db/stores/packets.py), line 495)
- `_captures(connection: Any, decision_id: str) -> list[str]` ([source](../../../../../../../src/learnloop/db/stores/packets.py), line 556) — The diagnosis family's frozen captures of ``decision_id``: the id itself when it is one, else those the decision's text writes speak through (a diagnosis record's ``attempt_diagnoses`` row).

## Who imports or calls it

> [!note] Static evidence boundary
> “Calls” below means a direct call through a statically imported name that the AST can resolve. Registry, entry-point, reflection, and string-based dispatch can add runtime consumers.

- [[Reference/Modules/learnloop/daily_plan/engine|learnloop.daily_plan.engine]] — imports `module`; statically calls `write_with_packets`
- [[Reference/Modules/learnloop/daily_plan/router_chooser|learnloop.daily_plan.router_chooser]] — imports `call_inputs`, `policy_card_inputs`; statically calls `call_inputs`, `policy_card_inputs`
- [[Reference/Modules/learnloop/followup_run/router|learnloop.followup_run.router]] — imports `module`; statically calls `write_under`
- [[Reference/Modules/learnloop/router/card|learnloop.router.card]] — imports `card_inventory`, `card_sections`; statically calls `card_inventory`, `card_sections`
- [[Reference/Modules/learnloop/scheduling/router_forecasts|learnloop.scheduling.router_forecasts]] — imports `module`

## Dependencies

### LearnLoop dependencies

- [[Reference/Modules/learnloop/db/evidence_cutoff|learnloop.db.evidence_cutoff]] — imports `Cutoff`
- [[Reference/Modules/learnloop/db/stores/input_captures|learnloop.db.stores.input_captures]] — imports `packet_detail`; calls `packet_detail`
- [[Reference/Modules/learnloop/provenance|learnloop.provenance]] — imports `DecisionRecord`, `module`; calls `DecisionRecord`, `ref`, `write`

### Platform and third-party dependencies

- Standard library: `__future__`, `collections`, `dataclasses`, `datetime`, `functools`, `hashlib`, `json`, `typing`
- Third party: none imported directly

## Larger workflow participation

Use this module in context through:

- [[Inspect Persistent State]]
- [[Doctor Migrations and Recovery]]

Static participation evidence comes from [[Reference/Modules/learnloop/daily_plan/engine|learnloop.daily_plan.engine]], [[Reference/Modules/learnloop/daily_plan/router_chooser|learnloop.daily_plan.router_chooser]], [[Reference/Modules/learnloop/followup_run/router|learnloop.followup_run.router]], [[Reference/Modules/learnloop/router/card|learnloop.router.card]], [[Reference/Modules/learnloop/scheduling/router_forecasts|learnloop.scheduling.router_forecasts]].

The workflow notes own end-to-end sequencing; this reference owns only the module-level source map, contracts, and change surface.

## Tests that define behavior

- [tests/test_ep2_packet_claims.py](../../../../../../../tests/test_ep2_packet_claims.py) — direct import
  - `test_a_call_still_out_at_the_decision_reads_attempted_and_pending_never_not_sent`
  - `test_a_chat_answer_the_provider_could_not_repair_claims_nothing_sent_or_exact`
  - `test_a_decider_input_limit_rejection_reads_attempted_and_failed_with_no_sent_claim`
  - `test_a_learning_objects_inventory_row_carries_its_key`
  - `test_an_answered_call_claims_its_prepared_prompt_never_an_exact_one`
  - `test_only_a_refusal_before_any_operation_reads_not_sent`
  - `test_the_workflow_followup_persists_its_packets_under_its_gate_record`
  - `test_the_workflow_followups_packets_move_no_other_record`
  - `test_untraced_mid_block_packets_move_no_other_record`
- [tests/test_ep2_packet_manifests.py](../../../../../../../tests/test_ep2_packet_manifests.py) — direct import
  - `test_a_corrected_answer_names_the_operation_that_produced_it`
  - `test_a_diagnosis_input_reads_through_its_capture_with_no_second_record`
  - `test_a_packet_that_cannot_be_built_never_fails_the_learners_action`
  - `test_a_refusal_before_any_operation_reads_not_sent_and_one_inside_does_not`
  - `test_as_recorded_reads_every_payload_and_is_unchanged_by_later_corrections`
  - `test_each_routed_model_call_records_what_it_was_shown_under_the_answer_it_fed`
  - `test_retention_prunes_only_bytes_and_the_manifest_core_stays`

## Modification guidance

- Change persistence mechanics or the owning table-family API here. Schema changes must include a migration, an explicit table role, and rebuild/compatibility review.
- Run the directly importing tests below, then the architecture/import-linter checks when imports or public ownership change.
- Treat `__all__` as an intentional compatibility surface and update consumers and documentation when it changes.

### Regeneration and review checklist

1. Modify [src/learnloop/db/stores/packets.py](../../../../../../../src/learnloop/db/stores/packets.py) and its owning tests.
2. Regenerate [[Module Catalog]] so imports, symbols, source provenance, and test anchors remain current.
3. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_validate.py`.
4. If ownership or workflow behavior changed, update the linked canonical concept or workflow note—not a duplicate explanation here.
